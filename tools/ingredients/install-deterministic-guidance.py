"""Install the shared calculation module without touching ranking/model code."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[3]

def main():
    root = ROOT/'chefkix-ai-service/src/ingredient_policy.py'
    text = root.read_text(encoding='utf-8')
    start = text.find('CONTEXT_TERMS = {')
    end = text.find('\ndef evaluate_pair(',start)
    if start >= 0 and end >= 0:
        text = text[:start] + '''def quantity_value(value):
    from src.substitution_guidance import quantity_value as parse
    return parse(value)


def guidance(original: str, candidate: str, **kwargs) -> dict:
    from src.substitution_guidance import guidance as calculate
    return calculate(original, candidate, **kwargs)

''' + text[end:]
        text = text.replace('Guidance fallback\nuses only a registered legacy graph ratio and is explicitly unverified.',
            'Guidance uses source-bound arithmetic; fallback estimates are separate from\nverified cooking references and never apply a universal graph ratio.')
        for unused in ['from fractions import Fraction\n','import hashlib\n','import math\n']:
            text = text.replace(unused,'')
        root.write_text(text,encoding='utf-8')
    for name in ['ingredient_policy.py','substitution_guidance.py']:
        shutil.copy2(ROOT/'chefkix-ai-service/src'/name,ROOT/'.local-demo-20261231/chefkix-ai-service/src'/name)
    print('Installed deterministic amount/method engine in both AI checkouts. Ranking code unchanged.')

if __name__ == '__main__': main()
