#!/usr/bin/env python3
"""첨부 문서(HWP·HWPX·PDF) -> 본문 텍스트. 공개 공고 문서만 다룬다.

HWP(5.x)는 OLE 복합문서: BodyText/SectionN 스트림(압축 시 raw deflate)의 레코드 중
HWPTAG_PARA_TEXT(67)가 UTF-16LE 문단 텍스트다. 인라인·확장 컨트롤 문자는 8 wchar 를 차지하므로 건너뛴다.
"""
import io
import re
import struct
import zipfile
import zlib

PARA_TEXT = 67
_SKIP8 = set(range(1, 10)) | {11, 12} | set(range(14, 24))


def _hwp5_text(data):
    import olefile  # CI 에서 pip install olefile
    ole = olefile.OleFileIO(io.BytesIO(data))
    header = ole.openstream("FileHeader").read()
    compressed = bool(struct.unpack_from("<I", header, 36)[0] & 1)
    out = []
    secs = sorted([e for e in ole.listdir() if len(e) == 2 and e[0] == "BodyText"], key=lambda e: int(re.sub(r"\D", "", e[1]) or 0))
    for e in secs:
        raw = ole.openstream(e).read()
        if compressed:
            raw = zlib.decompress(raw, -15)
        i = 0
        while i + 4 <= len(raw):
            h = struct.unpack_from("<I", raw, i)[0]
            tag, size = h & 0x3FF, (h >> 20) & 0xFFF
            i += 4
            if size == 0xFFF:
                size = struct.unpack_from("<I", raw, i)[0]
                i += 4
            if tag == PARA_TEXT:
                buf = raw[i:i + size]
                chars, j = [], 0
                while j + 2 <= len(buf):
                    c = struct.unpack_from("<H", buf, j)[0]
                    if c in _SKIP8:
                        j += 16
                        continue
                    if c >= 32:
                        chars.append(chr(c))
                    elif c in (10, 13):
                        chars.append("\n")
                    j += 2
                out.append("".join(chars))
            i += size
    return "\n".join(t for t in out if t.strip())


def _hwpx_text(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    parts = sorted(n for n in z.namelist() if re.match(r"Contents/section\d+\.xml", n))
    texts = []
    for n in parts:
        xml = z.read(n).decode("utf-8", "replace")
        texts += re.findall(r"<hp:t[^>]*>([^<]*)</hp:t>", xml)
    return "\n".join(texts)


def _pdf_text(data):
    from pypdf import PdfReader  # CI 에서 pip install pypdf
    return "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages[:80])


def to_text(data, name=""):
    """-> (본문, "") 또는 ("", 사유)"""
    head, nm = data[:8], (name or "").lower()
    try:
        if head.startswith(b"%PDF"):
            t, bad = _pdf_text(data) if len(data) < 15_000_000 else "", "PDF 글자 없음(스캔본이거나 용량 초과)"
        elif head.startswith(b"\xd0\xcf\x11\xe0") or nm.endswith(".hwp"):
            t, bad = _hwp5_text(data), "HWP 본문 추출 실패"
        elif head.startswith(b"PK"):
            t, bad = _hwpx_text(data), "압축 문서 본문 없음"
        else:
            return "", "지원하지 않는 형식"
    except Exception as e:  # noqa: BLE001
        return "", f"추출 오류: {str(e)[:80]}"
    return (t, "") if len(t.strip()) > 200 else ("", bad)


KEY = re.compile(r"자격|실적|평가|배점|과업|요구|차시|시간|대상|인원|기간|예산|금액|산출|납품|제출|공동수급|하도급|운영|콘텐츠|강사")


def squeeze(text, cap=14000):
    """무료 AI 가 한 번에 읽을 길이로 줄인다: 앞부분 4,000자 + 자격·평가·과업 등 판단에 쓰는 줄 우선, 원래 순서 유지."""
    text = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", text)).strip()
    if len(text) <= cap:
        return text
    lines, head = text[4000:].split("\n"), text[:4000]
    left, keep = cap - 4100, set()
    for want in (True, False):
        for i, ln in enumerate(lines):
            if i not in keep and bool(KEY.search(ln)) == want and len(ln) + 1 <= left:
                keep.add(i)
                left -= len(ln) + 1
    return head + "\n(중간 일부 생략)\n" + "\n".join(lines[i] for i in sorted(keep))
