#!/usr/bin/env python3
"""Runs utils/cross_llm_audit.py on this branch without writing into the production tree.

The tool keeps its inputs, outputs and registry under ~/protocol_pulse. Here HOME points at a mirror folder, so the tool runs
unchanged and everything it writes stays in the mirror. The mirror holds the files of one commit, taken with git, so all
reviewers read the same code. Keys are read by name through video_pipeline_v3/relay.py, stay inside this process and are never
shown.

Grok: the site's xAI gateway allows $1.00 per UTC day. This process has its own copy of the gateway and its own ledger, and
counts production's spend of the day on top: a call that could take the sum over the limit is not made. --grok-model names a
smaller model for packages that no longer fit into the day.

  run_audit.py MIRROR build [names]                           write the packages, scan them for keys, show sizes
  run_audit.py MIRROR ping                                    one tiny call per reviewer (Grok: a free look at the key)
  run_audit.py MIRROR 1 [names] --models gemini gpt4o grok    cycle 1
  run_audit.py MIRROR consensus1 [names]                      the tool's own summary of cycle 1 (needs Anthropic credit)
  run_audit.py MIRROR 2 [names] --models ...                  cycle 2 on the code after the fixes (build again first): every reviewer sees all
                                                              findings of cycle 1 in full and what became of each (CYCLE1_DISPOSITIONS.md)
  run_audit.py MIRROR summary2 [names]                        the tool's own summary of cycle 2, written by Claude through the API: a second
                                                              opinion on FINAL_CONSENSUS.md, which is written by hand after trying each claim
"""
import argparse
import concurrent.futures as cf
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROD = Path('/home/ultron/protocol_pulse')  # read only
PROD_LEDGER = PROD / 'data/xai_budget.json'
sys.path.insert(0, str(HERE))
from packages import BASE_COMMIT, PACKAGES, QUESTIONS, STACK, TASK  # noqa: E402

# The name the tool reads -> the name of this project's key.
KEYS = {'OPENAI_API_KEY': 'OPENAI_API_KEY', 'ANTHROPIC_API_KEY': 'ANTHROPIC_API_KEY', 'GEMINI_API_KEY': 'GEMINI_API_KEY_MEDLEY',
        'XAI_API_KEY': 'XAI_API_KEY_MEDLEY'}
SECRET = re.compile(r'sk-[A-Za-z0-9_-]{20,}|xai-[A-Za-z0-9]{20,}|AIza[\w-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|whsec_\w{16,}'
                    r'|[rs]k_(live|test)_\w{16,}|-----BEGIN|(?i:(password|secret|token|api_key)\s*[=:]\s*["\'][^"\'{}\s]{10,}["\'])')
GROK_CAP = 1.00
GROK_MODEL = ['grok-3-latest']  # the audit tool's own choice
MODELS = ('gemini', 'gpt4o', 'grok')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def keys():
    relay = load('relay', PROD / 'video_pipeline_v3/relay.py')  # it looks for the settings next to its own folder
    for want, name in KEYS.items():
        os.environ[want] = relay.get_key(name, required=False)
    os.environ['GEMINI_MODEL'] = 'gemini-2.5-pro'
    os.environ['TELEGRAM_BOT_TOKEN'] = os.environ['TELEGRAM_CHAT_ID'] = ''  # empty, so that nothing can load them later


def tool(mirror):
    """The audit tool as it is in this repository, looking at the mirror instead of production."""
    base = mirror / 'protocol_pulse'
    for d in ('docs/gospels', 'docs/audits', 'core/services', 'data'):
        (base / d).mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / 'F500_GOSPEL.md', base / 'docs/gospels/F500_GOSPEL.md')
    shutil.copy(REPO / 'core/services/xai_gateway.py', base / 'core/services/xai_gateway.py')
    os.environ['HOME'] = str(mirror)
    t = load('cross_llm_audit', REPO / 'utils/cross_llm_audit.py')
    assert t.BASE == base and t.AUDITS == base / 'docs/audits', 'the tool does not look at the mirror'
    for name in PACKAGES:
        t.FEATURE_MAP[f'f500-{name}'] = ('F500_GOSPEL.md', 'website-integration')
        t.CUSTOM_REVIEW_TASKS[f'f500-{name}'] = TASK.format(questions=QUESTIONS[name])
        t.HIGH_STAKES.add(f'f500-{name}')  # always two cycles
    return t


def git(*args):
    return subprocess.run(['git', '-C', str(REPO), *args], check=True, capture_output=True, text=True).stdout


def build(t, mirror, names, commit):
    faults = 0
    for name in names:
        tree = mirror / 'worktrees' / f'f500-{name}'
        shutil.rmtree(tree, ignore_errors=True)
        files = []
        for want in PACKAGES[name]:
            if want.startswith(('diff:', 'since:')):  # what this release changed in a file that is too large to send whole; since:COMMIT, what a commit had not yet
                base, paths = (BASE_COMMIT, want[5:].split()) if want.startswith('diff:') else (want[6:].split()[0], want.split()[1:])
                rel, text = f'CHANGES_{len(files)}.diff', git('diff', '-U6', base, commit, '--', *paths)
            else:
                rel, text = want, git('show', f'{commit}:{want}')
            (tree / rel).parent.mkdir(parents=True, exist_ok=True)
            (tree / rel).write_text(text)
            files.append(rel)
        assert len(files) <= 20, f'{name}: the tool reads 20 files, this package has {len(files)}'
        assert all((tree / f).stat().st_size < 220_000 for f in files), f'{name}: a file is too large for the tool'
        t.EXPLICIT_FILES[f'f500-{name}'] = files
        text = t.build_audit_package(f'f500-{name}')
        a, b = text.index('## TECHNOLOGY STACK'), text.index('## THE CODE')
        text = text[:a] + STACK + '\n\n---\n\n' + text[b:]
        assert all(f'### File: {f} ' in text for f in files), f'{name}: a file is missing from the package'
        found = sorted({m[0][:14] + '…' for m in SECRET.finditer(text)})
        faults += bool(found)
        out = t.AUDITS / f'f500-{name}'
        out.mkdir(parents=True, exist_ok=True)
        if (out / 'C1_GEMINI.md').exists() and not (out / 'C1_PACKAGE.json').exists():
            (out / 'PACKAGE.json').rename(out / 'C1_PACKAGE.json')  # what cycle 1 read
        (out / 'AUDIT_PACKAGE.md').write_text(text)
        (out / 'PACKAGE.json').write_text(json.dumps({'commit': commit, 'files': PACKAGES[name], 'chars': len(text),
                                                      'sha256': hashlib.sha256(text.encode()).hexdigest()}, indent=1))
        print(f'{name:9} {len(files):2} files {len(text):7,} characters  ', 'LOOKS LIKE A KEY: ' + str(found) if found else 'no key found')
    if faults:
        sys.exit('stop: look at the strings above before anything is sent')


def record_use(log):
    """Notes the token counts that each provider reports."""
    import anthropic.resources.messages as am
    import google.genai.models as gm
    import openai.resources.chat.completions as oc

    def wrap(cls, method, read):
        old = getattr(cls, method)

        def new(self, *a, **k):
            r = old(self, *a, **k)
            if not (hasattr(r, 'usage') or hasattr(r, 'usage_metadata')):  # the raw answer, asked for its headers
                return r
            u = read(r)
            log.append({'model': k.get('model'), 'in': u[0] or 0, 'out': u[1] or 0, 'end': str(u[2])})
            return r
        setattr(cls, method, new)
    wrap(gm.Models, 'generate_content', lambda r: (r.usage_metadata.prompt_token_count, (r.usage_metadata.candidates_token_count or 0)
                                                   + (r.usage_metadata.thoughts_token_count or 0), r.candidates[0].finish_reason))
    wrap(oc.Completions, 'create', lambda r: (r.usage.prompt_tokens, r.usage.completion_tokens, r.choices[0].finish_reason))
    wrap(am.Messages, 'create', lambda r: (r.usage.input_tokens, r.usage.output_tokens, r.stop_reason))


def spent_today(path):
    try:
        d = json.loads(path.read_text())
        return d['est_usd'] if d.get('date') == datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d') else 0.0
    except (OSError, ValueError, KeyError):
        return 0.0


def grok(t, prompt, results, errors):
    ours, theirs = spent_today(t.BASE / 'data/xai_budget.json'), spent_today(PROD_LEDGER)
    gw = load('xai_gateway', t.BASE / 'core/services/xai_gateway.py')
    price = gw.TOKEN_PRICES[GROK_MODEL[0]]  # dollars for a million tokens
    most = (len(prompt) / 3 * price['input'] + 6000 * price['output']) / 1e6
    if ours + theirs + most > GROK_CAP:
        errors['grok'] = (f'not called: the day stands at ${theirs:.2f} in production and ${ours:.2f} here, this call could cost ${most:.2f}, '
                          f'the limit is ${GROK_CAP:.2f}')
        return
    # The tool's own call, with more time: the gateway's 60 seconds are too short for a package of this size.
    r = gw.chat([{'role': 'user', 'content': prompt}], model=GROK_MODEL[0], max_tokens=6000, temperature=0.3, for_audit=True, timeout=400)
    if isinstance(r, str) and r:
        results['grok'] = r
    else:
        errors['grok'] = getattr(r, 'reason', 'no answer from the API')


def ask(t, models, prompt):
    results, errors = {}, {}
    call = {'gemini': t.call_gemini, 'gpt4o': t.call_gpt4o, 'grok': lambda *a: grok(t, *a)}
    with cf.ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda m: call[m](prompt, results, errors), models))
    return results, errors


def replies(out, n):
    return {m: (out / f'C{n}_{m.upper()}.md').read_text() for m in MODELS if (out / f'C{n}_{m.upper()}.md').exists()}


AFTER = """## THE CODE AFTER THE FIXES (commit {commit}). This is NOT the code of cycle 1
Every finding of cycle 1 was tried against the running site or the code; the table above says what became of it. Before you repeat a finding, look for
the fix below. Say for each finding that you made or support: FIXED, NOT FIXED or WRONGLY FIXED, with file and line. Where the table says that a finding
is not a fault or was kept, say whether the reason holds. Then look for what nobody has seen yet, above all in what the fixes changed.
If there is no output of yours above, this is your first look: review the code as in cycle 1.

{questions}
"""


def second_prompt(t, name, out):
    """The tool's own prompt, but with the findings in full (it cuts them) and with the new code announced as new."""
    first, text = replies(out, 1), (HERE / 'CYCLE1_DISPOSITIONS.md').read_text()
    mine = re.search(rf'^## Package `{name}`.*?(?=^## |\Z)', text, re.M | re.S)[0]
    prompt = t.build_cycle2_prompt(f'f500-{name}', (out / 'AUDIT_PACKAGE.md').read_text(), first, 'CONSENSUS-GOES-HERE')
    old = "## ORIGINAL CODE (same code as Cycle 1)"
    assert prompt.count(old) == 1 and prompt.count('CONSENSUS-GOES-HERE') == 1
    prompt = prompt.replace('CONSENSUS-GOES-HERE', text[:text.index('## Package')] + mine)
    for m, reply in first.items():
        cut = f'CYCLE 1 OUTPUT\n{reply[:5000]}'
        assert cut in prompt, m
        prompt = prompt.replace(cut, f'CYCLE 1 OUTPUT\n{reply}')
    commit = json.loads((out / 'PACKAGE.json').read_text())['commit'][:9]
    return prompt.replace(old, AFTER.format(commit=commit, questions='The questions of cycle 1, still the ones to answer:\n' + QUESTIONS[name]))


def summary(t, name, out):
    """The tool reads the first 8,000 characters of a reply; the list of what to change stands at its end, so that goes first."""
    def front(text):
        at = max(text.upper().rfind(k) for k in ('FINAL PRIORITY LIST', 'PRIORITY ACTION PLAN'))
        return (text[at:] + '\n\n' if at > 0 else '') + text
    return t.synthesize_consensus(f'f500-{name}', 2, {m: front(x) for m, x in replies(out, 2).items()}, {}, replies(out, 1))


def cycle(t, n, names, models, use):
    def one(name):
        out = t.AUDITS / f'f500-{name}'
        prompt = (out / 'AUDIT_PACKAGE.md').read_text()
        if n == 2:
            prompt = second_prompt(t, name, out)
            (out / 'C2_PROMPT.md').write_text(prompt)
        t0 = time.time()
        results, errors = ask(t, models, prompt)
        for m, text in results.items():
            (out / f'C{n}_{m.upper()}.md').write_text(text)
        return name, round(time.time() - t0), {m: len(x) for m, x in results.items()}, errors
    with cf.ThreadPoolExecutor(2) as pool:
        for r in pool.map(one, names):
            print('package %s, %s s, characters %s, failed %s' % r, flush=True)
    with open(t.AUDITS / 'USE.jsonl', 'a') as f:
        for u in use:
            f.write(json.dumps({'cycle': n, **u}) + '\n')
    print('grok today: here $%.3f, production $%.3f' % (spent_today(t.BASE / 'data/xai_budget.json'), spent_today(PROD_LEDGER)))


def ping(t, use):
    import anthropic
    import openai
    print(json.dumps(ask(t, ['gemini', 'gpt4o'], 'Answer with the single word: ready')))
    try:
        r = openai.OpenAI().chat.completions.with_raw_response.create(model='gpt-4o', max_completion_tokens=3, messages=[{'role': 'user', 'content': 'Hi'}])
        print('gpt4o limits:', {k: v for k, v in r.headers.items() if k.startswith('x-ratelimit-limit')})
    except Exception as e:
        print('gpt4o:', type(e).__name__, str(e)[:160])
    try:
        r = anthropic.Anthropic().messages.create(model='claude-sonnet-4-6', max_tokens=5, messages=[{'role': 'user', 'content': 'Answer with the single word: ready'}])
        print('claude:', r.content[0].text)
    except Exception as e:
        print('claude:', type(e).__name__, str(e)[:160])
    try:
        req = urllib.request.Request('https://api.x.ai/v1/api-key', headers={'Authorization': 'Bearer ' + os.environ['XAI_API_KEY'], 'User-Agent': 'audit/1.0'})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read())
        print('grok key:', {k: v for k, v in d.items() if 'blocked' in k or 'disabled' in k})
    except Exception as e:
        print('grok key:', type(e).__name__, str(e)[:160])
    print(use)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mirror', type=Path)
    p.add_argument('step', choices=['build', 'ping', '1', 'consensus1', '2', 'summary2'])
    p.add_argument('names', nargs='*')
    p.add_argument('--models', nargs='+', default=list(MODELS), choices=MODELS)
    p.add_argument('--commit', default='HEAD')
    p.add_argument('--grok-model', default=GROK_MODEL[0])
    a = p.parse_args()
    GROK_MODEL[0] = a.grok_model
    mirror = a.mirror.resolve()
    mirror.mkdir(parents=True, exist_ok=True)
    commit = git('rev-parse', a.commit).strip()
    if a.step != 'build':
        keys()
    t, names, use = tool(mirror), a.names or list(PACKAGES), []
    if a.step == 'build':
        return build(t, mirror, names, commit)
    record_use(use)
    if a.step == 'ping':
        return ping(t, use)
    if a.step == 'consensus1':
        for name in names:
            out = t.AUDITS / f'f500-{name}'
            got = replies(out, 1)
            (out / 'C1_CONSENSUS.md').write_text(t.synthesize_consensus(f'f500-{name}', 1, got, {}))
            print(name, 'summary written from', list(got))
        return
    if a.step == 'summary2':
        with cf.ThreadPoolExecutor(3) as pool:
            for name, text in zip(names, pool.map(lambda name: summary(t, name, t.AUDITS / f'f500-{name}'), names)):
                (t.AUDITS / f'f500-{name}' / 'C2_SUMMARY.md').write_text(text)
                print(name, len(text), 'characters')
        return
    cycle(t, int(a.step), names, a.models, use)


if __name__ == '__main__':
    main()
