"""표준안 스킬 묶음(zip) 만들기: python3 -m proposal_studio.std.build_skill <출력.zip>
스킬 문서(.claude/skills/visang-proposal-standard)와 엔진(std)을 한 파일로 묶는다. 실제 제안 내용은 들어가지 않는다."""
import sys,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[2]; N='visang-proposal-standard'
def main(out):
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((R/'.claude/skills'/N).rglob('*')):
            if p.is_file(): z.write(p,f'{N}/{p.relative_to(R/".claude/skills"/N)}')
        z.write(R/'proposal_studio/__init__.py',f'{N}/scripts/proposal_studio/__init__.py')
        for p in sorted((R/'proposal_studio/std').rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.name!='build_skill.py': z.write(p,f'{N}/scripts/{p.relative_to(R)}')
        for n in ('logo_visang.png','logo_vivasam.jpg'): z.write(R/'proposal_studio/assets'/n,f'{N}/scripts/proposal_studio/assets/{n}')
        return len(z.namelist())
if __name__=='__main__': print(main(sys.argv[1]),'개 파일')
