#!/usr/bin/env python3.11
"""
Batch YY pipeline — uses pre-segmented input files.

Reads pre-segmented sentences (one per line, space-separated tokens).
Splits at punctuation boundaries (matching production), then runs:
spaCy POS → REPP → align → YY → ACE parse.

Usage:
    python3 yy_batch2.py --ace ./ace --grammar ./zhs.image < segmented.txt > results.tsv
"""
import argparse
import re
import subprocess
import sys

import os as _os
SPLIT_PUNCT = set('。！？；.!?;') if _os.environ.get('NO_COMMA_SPLIT') == '1' else set('。！？；，.!?;')


CLOSERS = set('”’」』）)》〉】')


def split_sentence(segmented_line):
    """Split at sentence and clause punctuation. A closing quote or bracket that follows the
    punctuation stays with the chunk it closes (…… ！ ” 小梅 问道 。 -> […… ！ ”] [小梅 问道 。])."""
    tokens = segmented_line.split()
    chunks = []
    current = []
    quotes = 0
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        current.append(tok)
        quotes += tok.count('"')
        if tok in SPLIT_PUNCT:
            while i + 1 < len(tokens) and (tokens[i + 1] in CLOSERS or (tokens[i + 1] == '"' and quotes % 2 == 1)):
                i += 1
                current.append(tokens[i])
                quotes += tokens[i].count('"')
            chunks.append(' '.join(current))
            current = []
        i += 1
    if current:
        chunks.append(' '.join(current))
    return [c for c in chunks if c.strip()]


def extract_all_results(raw):
    """Extract all (derivation, mrs) pairs from ACE tsdb-stdout output.

    ACE packs results as nested s-exprs inside (:results . ...).
    Each result block has (:result-id . N) (:derivation ."...") (:mrs ."...") (:flags ...).
    Returns list of (derivation_str, mrs_str) tuples, empty list if no results.
    """
    results = []
    for m in re.finditer(r'\(:result-id \. \d+\)', raw):
        start = m.start()
        d_start = raw.find('(:derivation .', start)
        if d_start < 0 or d_start > start + 50000:
            continue
        m_start = raw.find('(:mrs .', d_start)
        if m_start < 0:
            continue
        f_start = raw.find('(:flags ', m_start)
        if f_start < 0:
            continue
        deriv = raw[d_start + len('(:derivation '):m_start].strip()
        if deriv.endswith(')'):
            deriv = deriv[:-1].rstrip()
        mrs = raw[m_start + len('(:mrs '):f_start].strip()
        if mrs.endswith(')'):
            mrs = mrs[:-1].rstrip()
        results.append((deriv, mrs))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ace', required=True)
    parser.add_argument('--grammar', required=True)
    parser.add_argument('--no-split', action='store_true', help='Disable punctuation splitting')
    parser.add_argument('--no-pos', action='store_true', help='Send YY tokens without POS tags, so POS-activated generic entries never fire')
    parser.add_argument('--lattice', action='store_true', help='For a token with no lexical entry that divides into lexicon words, send the division instead (all divisions, as a lattice)')
    parser.add_argument('--pos-cache', help='JSON file caching spaCy POS tags for this input')
    parser.add_argument('-n', '--max-results', type=int, default=1, help='Max readings per sentence (default 1)')
    args = parser.parse_args()

    lines = [l.strip() for l in sys.stdin if l.strip()]
    total = len(lines)

    if args.no_split:
        chunks = lines
        chunk_map = list(range(total))
    else:
        chunks = []
        chunk_map = []
        for i, line in enumerate(lines):
            parts = split_sentence(line)
            for part in parts:
                chunks.append(part)
                chunk_map.append(i)

    n_chunks = len(chunks)
    print(f"Loading spaCy for POS tagging...", file=sys.stderr)
    if not args.no_split:
        print(f"Split {total} sentences into {n_chunks} chunks", file=sys.stderr)
    sys.stderr.flush()

    import json, os
    if args.no_pos:
        all_pos = [[] for _ in chunks]
    elif args.pos_cache and os.path.exists(args.pos_cache):
        all_pos = json.load(open(args.pos_cache, encoding='utf-8'))
        assert len(all_pos) == n_chunks, 'POS cache does not match input'
    else:
        import spacy
        nlp = spacy.load("zh_core_web_trf")
        nlp.max_length = 2_000_000
        all_pos = []
        for i, line in enumerate(chunks):
            doc = nlp(line)
            all_pos.append([
                {'text': t.text, 'tag': t.tag_, 'idx_start': t.idx, 'idx_end': t.idx + len(t.text)}
                for t in doc
            ])
        if args.pos_cache:
            json.dump(all_pos, open(args.pos_cache, 'w', encoding='utf-8'), ensure_ascii=False)

    print(f"Running REPP batch...", file=sys.stderr)
    sys.stderr.flush()
    input_text = '\n'.join(chunks) + '\n'
    result = subprocess.run(
        [args.ace, '-Ev', '-g', args.grammar],
        input=input_text, text=True, capture_output=True, timeout=600
    )

    all_repp = []
    for rline in result.stdout.split('\n'):
        rline = rline.strip()
        if not rline:
            continue
        tokens = []
        for m in re.finditer(r'(\S+)<(\d+):(\d+)>', rline):
            tokens.append((m.group(1), int(m.group(2)), int(m.group(3))))
        if tokens:
            all_repp.append(tokens)

    print(f"Got {len(all_repp)} REPP results for {n_chunks} chunks", file=sys.stderr)
    while len(all_repp) < n_chunks:
        all_repp.append([])

    STEMS = load_stems() if args.lattice else None
    print(f"Building YY strings...", file=sys.stderr)
    sys.stderr.flush()
    yy_lines = []
    for i in range(n_chunks):
        if all_repp[i]:
            if args.no_pos:
                toks = [{'text': t, 'cfrom': cf, 'cto': ct, 'tag': None, 'prob': 1.0} for (t, cf, ct) in all_repp[i]]
            else:
                toks = align(all_repp[i], all_pos[i])
            yy_lines.append(build_lattice(toks, STEMS if args.lattice else None))
        elif all_pos[i]:
            yy_lines.append(fallback_yy(all_pos[i]))
        else:
            yy_lines.append("")

    nonempty_indices = [i for i, y in enumerate(yy_lines) if y]
    print(f"Parsing {len(nonempty_indices)} YY strings...", file=sys.stderr)
    sys.stderr.flush()

    yy_input = '\n'.join(yy_lines[i] for i in nonempty_indices) + '\n'
    ace_cmd = [args.ace, '-g', args.grammar, '-yy', '-n', str(args.max_results), '--tsdb-stdout','--max-chart-megabytes=10000','--max-unpack-megabytes=10000', '--timeout', '30']
    proc = subprocess.Popen(
        ace_cmd,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    stdout, stderr = proc.communicate(input=yy_input)

    if args.no_split:
        sys.stdout.write(stdout)
    else:
        ace_lines = []
        for line in stdout.strip().split('\n'):
            if re.search(r'\(:readings \. \d+\)', line):
                ace_lines.append(line.strip())

        chunk_ace = [''] * n_chunks
        for pos, idx in enumerate(nonempty_indices):
            if pos < len(ace_lines):
                chunk_ace[idx] = ace_lines[pos]

        for sent_idx in range(total):
            chunk_indices = [j for j in range(n_chunks) if chunk_map[j] == sent_idx]
            chunk_readings = []
            chunk_pedges = []
            chunk_results = []
            for j in chunk_indices:
                raw = chunk_ace[j]
                rm = re.search(r'\(:readings \. (\d+)\)', raw)
                pm = re.search(r'\(:pedges \. (\d+)\)', raw)
                chunk_readings.append(int(rm.group(1)) if rm else 0)
                chunk_pedges.append(int(pm.group(1)) if pm else 0)
                chunk_results.append(extract_all_results(raw))

            total_readings = min(chunk_readings) if chunk_readings else 0
            total_pedges = sum(chunk_pedges)
            n_ch = len(chunk_indices)
            n_parsed = sum(1 for r in chunk_readings if r > 0)

            p_input = lines[sent_idx].replace('"', '\\"')
            out = (f'({sent_idx}) (:readings . {total_readings}) (:pedges . {total_pedges}) '
                   f'(:chunks . {n_ch}) (:chunks-parsed . {n_parsed}) '
                   f'(:p-input . \\"{p_input}\\")')

            chunk_deriv_strs = []
            chunk_mrs_strs = []
            for results in chunk_results:
                if results:
                    derivs_in_chunk = [d for d, m in results if d]
                    mrs_in_chunk = [m for d, m in results if m]
                    chunk_deriv_strs.append(' ;;; '.join(derivs_in_chunk) if derivs_in_chunk else '')
                    chunk_mrs_strs.append(' ;;; '.join(mrs_in_chunk) if mrs_in_chunk else '')
                else:
                    chunk_deriv_strs.append('')
                    chunk_mrs_strs.append('')

            derivs = [d for d in chunk_deriv_strs if d]
            mrss = [m for m in chunk_mrs_strs if m]
            if derivs:
                out += ' (:derivation . ' + ' ||| '.join(derivs) + ')'
            if mrss:
                out += ' (:mrs . ' + ' ||| '.join(mrss) + ')'

            print(out)

    print(f"Done.", file=sys.stderr)


def align(repp_tokens, spacy_tokens):
    result = []
    for tok_text, cfrom, cto in repp_tokens:
        best_tag, best_overlap = "NN", 0
        for stok in spacy_tokens:
            ov = max(0, min(cto, stok['idx_end']) - max(cfrom, stok['idx_start']))
            if ov > best_overlap:
                best_overlap = ov
                best_tag = stok['tag']
        if best_overlap == 0:
            if re.match(r'^[a-zA-Z]', tok_text): best_tag = "FW"
            elif re.match(r'^[0-9]', tok_text): best_tag = "CD"
            elif re.match(r'^[。，！？；：、\u201c\u201d\u2018\u2019（）《》·]$', tok_text): best_tag = "PU"
        result.append({'text': tok_text, 'tag': best_tag, 'prob': 1.0, 'cfrom': cfrom, 'cto': cto})
    return result


def build_yy(tagged):
    parts = []
    for i, t in enumerate(tagged):
        esc = t['text'].replace('"', '\\"')
        parts.append(f'({i}, {i}, {i+1}, <{t["cfrom"]}:{t["cto"]}>, 1, "{esc}", 0, "null", "{t["tag"]}" {t["prob"]:.4f})')
    return ' '.join(parts)


def fallback_yy(spacy_tokens):
    tagged = []
    pos = 0
    for s in spacy_tokens:
        tagged.append({'text': s['text'], 'tag': s['tag'], 'prob': 1.0, 'cfrom': pos, 'cto': pos + len(s['text'])})
        pos += len(s['text']) + 1
    return build_yy(tagged)



def load_stems():
    """Single-token STEM values of every lexicon file in the current grammar directory."""
    import glob
    stems = set()
    for p in glob.glob('lex*.tdl'):
        for m in re.finditer(r'STEM\s*<\s*"([^"]*)"\s*>', open(p, encoding='utf-8').read()):
            stems.add(m.group(1))
    return stems


def pieces(text, stems):
    """All lexicon words that take part in some complete division of text; [] if none or text is known."""
    n = len(text)
    import os as _os
    known_too = _os.environ.get('LATTICE_KNOWN') == '1'
    if n < 2 or (text in stems and not known_too) or '·' in text or not re.search(r'[\u4e00-\u9fff]', text):
        return []
    fwd = [True] + [False] * n
    for i in range(1, n + 1):
        fwd[i] = any(fwd[j] and text[j:i] in stems for j in range(i))
    if not fwd[n]:
        return []
    bwd = [False] * n + [True]
    for j in range(n - 1, -1, -1):
        bwd[j] = any(bwd[i] and text[j:i] in stems for i in range(j + 1, n + 1))
    return [(j, i) for j in range(n) for i in range(j + 1, n + 1)
            if fwd[j] and bwd[i] and text[j:i] in stems]


def build_lattice(toks, stems):
    parts = []
    v = 0
    tid = 0
    for t in toks:
        ps = pieces(t['text'], stems) if stems is not None else []
        tagf = '' if t['tag'] is None else ', "%s" %.4f' % (t['tag'], t['prob'])
        if not ps:
            esc = t['text'].replace('"', '\\"')
            parts.append('(%d, %d, %d, <%d:%d>, 1, "%s", 0, "null"%s)' % (tid, v, v + 1, t['cfrom'], t['cto'], esc, tagf))
            tid += 1
            v += 1
        else:
            # one vertex per character boundary that some piece uses
            cuts = sorted(set([0, len(t['text'])] + [x for p in ps for x in p]))
            vx = {c: v + k for k, c in enumerate(cuts)}
            for (j, i) in ps:
                parts.append('(%d, %d, %d, <%d:%d>, 1, "%s", 0, "null")' % (tid, vx[j], vx[i], t['cfrom'] + j, t['cfrom'] + i, t['text'][j:i]))
                tid += 1
            # the segmenter's own token stays as one more path over the same span
            esc = t['text'].replace('"', '\\"')
            parts.append('(%d, %d, %d, <%d:%d>, 1, "%s", 0, "null"%s)' % (tid, v, vx[len(t['text'])], t['cfrom'], t['cto'], esc, tagf))
            tid += 1
            v = vx[len(t['text'])]
    return ' '.join(parts)


if __name__ == '__main__':
    main()
