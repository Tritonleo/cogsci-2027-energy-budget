"""Read-only public replay. No network calls, no user credentials required."""
from independent import check
from score import HOME,score
from first_round import run
from readable import render
import tempfile,shutil
from pathlib import Path
def main():
    check()
    with tempfile.TemporaryDirectory()as d:
        p=Path(d)
        for f in ['answers.csv','costs.csv','questions_answers.csv']:shutil.copy2(HOME/'results'/f,p/f)
        score(p);run(p);render(p,p/'questions.md')
        for a in p.glob('*.csv'):
            if a.read_bytes()!=(HOME/'results'/a.name).read_bytes():raise ValueError(a.name)
        assert (p/'questions.md').read_bytes()==(HOME/'questions.md').read_bytes()
        print('All derived public statistical tables and readable Q&A match.')
if __name__=='__main__':main()
