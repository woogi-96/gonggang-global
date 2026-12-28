"""코드로 그린 SVG 그림(로고·지구본·아바타·국기·아이콘). 외부 이미지나 실제 인물 사진은 쓰지 않는다.

[생성형 AI 사용 공개] SVG는 제공된 UI 목업을 참고해 생성형 AI(Anthropic Claude)가 코드로 그렸다.
"""
import base64
from functools import lru_cache

NAVY, BLUE, MINT = "#1A2B4A", "#29B6F6", "#26C6A2"


def _uri(svg):
    return f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"


def _img(svg, cls="", alt=""):
    return f'<img class="{cls}" alt="{alt}" src="{_uri(svg)}">'


def _svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'


GRAD = (
    '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    f'<stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{MINT}"/></linearGradient></defs>'
)


@lru_cache(None)
def logo():
    return _img(_svg(48, 48, GRAD + '<rect width="48" height="48" rx="13" fill="url(#g)"/>'
        '<g fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round"><circle cx="24" cy="24" r="13.5"/>'
        '<ellipse cx="24" cy="24" rx="6" ry="13.5"/><path d="M10.5 24h27M13 16.5h22M13 31.5h22"/></g>'), "gg-logo")


FLAGS = {
    "cn": '<rect width="30" height="20" fill="#EE1C25"/><path d="M5.0 2.0L5.7 4.1L7.9 4.1L6.1 5.4L6.8 7.4L5.0 6.1L3.2 7.4L3.9 5.4L2.1 4.1L4.3 4.1zM10.0 0.8L10.3 1.6L11.1 1.6L10.4 2.1L10.7 3.0L10.0 2.5L9.3 3.0L9.6 2.1L8.9 1.6L9.7 1.6zM12.0 2.8L12.3 3.6L13.1 3.6L12.4 4.1L12.7 5.0L12.0 4.5L11.3 5.0L11.6 4.1L10.9 3.6L11.7 3.6zM12.0 5.8L12.3 6.6L13.1 6.6L12.4 7.1L12.7 8.0L12.0 7.5L11.3 8.0L11.6 7.1L10.9 6.6L11.7 6.6zM10.0 7.8L10.3 8.6L11.1 8.6L10.4 9.1L10.7 10.0L10.0 9.5L9.3 10.0L9.6 9.1L8.9 8.6L9.7 8.6z" fill="#FF0"/>',
    "us": '<rect width="30" height="20" fill="#B22234"/><path d="M0 2.31h30M0 5.38h30M0 8.46h30M0 11.54h30M0 14.62h30M0 17.69h30" stroke="#fff" stroke-width="1.54"/><rect width="13" height="10.77" fill="#3C3B6E"/><path d="M2 2h.01M5 2h.01M8 2h.01M11 2h.01M2 5.4h.01M5 5.4h.01M8 5.4h.01M11 5.4h.01M2 8.8h.01M5 8.8h.01M8 8.8h.01M11 8.8h.01" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/>',
    "jp": '<rect width="30" height="20" fill="#fff"/><circle cx="15" cy="10" r="6" fill="#D9213B"/>',
    "vn": '<rect width="30" height="20" fill="#DA251D"/><path d="M15 4l1.4 4.2h4.4l-3.6 2.6 1.4 4.2L15 12.4 11.4 15l1.4-4.2-3.6-2.6h4.4z" fill="#FF0"/>',
    "tw": '<rect width="30" height="20" fill="#E3262D"/><rect width="15" height="10" fill="#1B2A8F"/><g stroke="#fff" stroke-width="1"><path d="M7.5 1.4v7.2M3.9 5h7.2M5 2.5l5 5M10 2.5l-5 5"/></g><circle cx="7.5" cy="5" r="1.9" fill="#fff"/>',
    "th": '<rect width="30" height="20" fill="#A51931"/><rect y="3.33" width="30" height="13.34" fill="#fff"/><rect y="6.67" width="30" height="6.66" fill="#2D2A4A"/>',
    "kr": '<rect width="30" height="20" fill="#fff"/><g transform="rotate(33.7 15 10)"><path d="M10 10a5 5 0 0 1 10 0z" fill="#CD2E3A"/><path d="M10 10a5 5 0 0 0 10 0z" fill="#0047A0"/><circle cx="12.5" cy="10" r="2.5" fill="#CD2E3A"/><circle cx="17.5" cy="10" r="2.5" fill="#0047A0"/></g>'
          '<g stroke="#111" stroke-width=".9"><path d="M4.2 6.2l2.5-3.7M5.3 6.9l2.5-3.7M6.4 7.6l2.5-3.7"/><path d="M23.3 16.1l2.5-3.7M22.2 15.4l2.5-3.7M21.1 14.7l2.5-3.7" stroke-dasharray="1.8 .8"/><path d="M4.2 13.8l2.5 3.7M5.3 13.1l2.5 3.7M6.4 12.4l2.5 3.7"/><path d="M23.3 3.9l2.5 3.7M22.2 4.6l2.5 3.7M21.1 5.3l2.5 3.7" stroke-dasharray="1.8 .8"/></g>',
}


@lru_cache(None)
def flag(code):
    return _img(_svg(30, 20, FLAGS[code]), "gg-flag")


@lru_cache(None)
def flag_uri(code):
    return _uri(_svg(30, 20, FLAGS[code]))


# 배경, 머리색, 옷, 머리 모양(long/short/bun), 안경
AVATARS = [
    ("#D6EEFC", "#4A3328", "#F7F3EE", "long", 0), ("#D3F5EA", "#2E211C", "#FFF6EA", "long", 0),
    ("#DEE3FC", "#1E1E2A", "#8FB8EE", "long", 1), ("#D6EEFC", "#2B2320", "#29B6F6", "short", 0),
    ("#D3F5EA", "#17171F", "#FFC94D", "short", 0), ("#DEE3FC", "#3A2A20", "#26C6A2", "short", 1),
    ("#FFE9D2", "#33211A", "#F48FB1", "bun", 0), ("#D6EEFC", "#5A3B2A", "#B39DDB", "bun", 0),
]


@lru_cache(None)
def avatar(i):
    bg, hair, top, style, glasses = AVATARS[i]
    skin, s = "#FBD9BF", ""
    if style == "long":
        s += f'<path d="M27 48c0-18 9-28 23-28s23 10 23 28c0 14 3 22 5 30H22c2-8 5-16 5-30z" fill="{hair}"/>'
    if style == "bun":
        s += f'<circle cx="50" cy="17" r="9" fill="{hair}"/>'
    s += f'<path d="M14 104c0-20 15-29 36-29s36 9 36 29z" fill="{top}"/><path d="M42 62h16v14c0 5-16 5-16 0z" fill="#F0C3A4"/>'
    s += f'<ellipse cx="50" cy="48" rx="18" ry="21" fill="{skin}"/>'
    if style == "short":
        s += f'<path d="M30 48c-3-19 7-28 21-28s22 9 19 28c-2-7-4-11-7-14-9 3-19 3-27 0-3 4-5 8-6 14z" fill="{hair}"/>'
    else:
        s += f'<path d="M30 50c-2-18 6-28 20-28s22 10 20 28c-3-9-7-14-14-19-6 7-16 9-26 19z" fill="{hair}"/>'
    s += '<g fill="#2A2430"><circle cx="43" cy="50" r="2.1"/><circle cx="57" cy="50" r="2.1"/></g>'
    s += '<path d="M44 58q6 6 12 0" fill="none" stroke="#C4574F" stroke-width="2.2" stroke-linecap="round"/>'
    s += '<g fill="#F7A58F" opacity=".55"><circle cx="38" cy="56" r="3"/><circle cx="62" cy="56" r="3"/></g>'
    if glasses:
        s += '<g fill="none" stroke="#4A4F63" stroke-width="1.7"><circle cx="43" cy="50" r="5.8"/><circle cx="57" cy="50" r="5.8"/><path d="M48.8 50h2.4"/></g>'
    return _img(_svg(100, 100, f'<rect width="100" height="100" fill="{bg}"/>{s}'), "gg-avatar")


def _student(x, y, k, shirt, bag, hair, long=False, flip=False):
    """배낭을 메고 손을 흔드는 학생."""
    sx = -k if flip else k
    g = f'<g transform="translate({x} {y}) scale({sx} {k})">'
    g += f'<path d="M17 0L31 -40" stroke="{shirt}" stroke-width="13" stroke-linecap="round"/><path d="M31 -42l3 -10" stroke="#FBCFB0" stroke-width="9" stroke-linecap="round"/><circle cx="35" cy="-57" r="7" fill="#FBCFB0"/>'
    g += f'<path d="M-24 62V8q0-20 22-20T21 8v54z" fill="{shirt}"/><path d="M-22 6q-10 6-9 34l14 14" stroke="{shirt}" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    g += f'<rect x="-19" y="2" width="33" height="46" rx="12" fill="{bag}"/><rect x="-13" y="25" width="21" height="15" rx="5" fill="#fff" opacity=".28"/><path d="M-9 2q6-9 13 0" stroke="{bag}" stroke-width="4" fill="none"/>'
    if long:
        g += f'<path d="M-21 -32q0-22 19-22t19 22v26q-19 9-38 0z" fill="{hair}"/>'
    g += '<rect x="-7" y="-20" width="11" height="13" fill="#F0BD9A"/><circle cx="0" cy="-33" r="17" fill="#FBCFB0"/>'
    g += f'<path d="M-19 -30q-3-26 19-26 19 0 18 18-9 2-15-6-4 11-14 9-2 8-8 5z" fill="{hair}"/>'
    g += '<circle cx="5" cy="-32" r="1.8" fill="#2A2430"/><circle cx="13" cy="-32" r="1.8" fill="#2A2430"/><path d="M4 -25q5 5 9 0" stroke="#C4574F" stroke-width="2" fill="none" stroke-linecap="round"/><circle cx="2" cy="-27" r="2.6" fill="#F7A58F" opacity=".6"/>'
    return g + "</g>"


def _leaf(x, y, rot, k, color):
    return f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><path d="M0 0C-20-22-18-62 0-88 18-62 20-22 0 0z" fill="{color}"/><path d="M0 0V-72M0-22l-9-9M0-22l9-9M0-42l-8-8M0-42l8-8" stroke="#fff" stroke-width="1.6" opacity=".7" fill="none"/></g>'


@lru_cache(None)
def hero():
    b = ('<defs><radialGradient id="o" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#E9F7FF"/><stop offset=".55" stop-color="#A9DBFA"/><stop offset="1" stop-color="#6DBDF2"/></radialGradient>'
         '<linearGradient id="l" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B8F0DB"/><stop offset="1" stop-color="#5FD3B5"/></linearGradient>'
         '<clipPath id="c"><circle cx="310" cy="190" r="138"/></clipPath><clipPath id="f"><path d="M0 0H640V318Q310 372 0 318z"/></clipPath></defs>')
    b += '<path d="M20 330Q0 240 80 232q40-70 110-30 60-60 150-40 90-60 160 6 110-20 118 78 20 60-14 84z" fill="#D3ECFB" opacity=".75"/>'
    b += '<g clip-path="url(#f)"><circle cx="310" cy="190" r="138" fill="url(#o)"/><g clip-path="url(#c)" fill="url(#l)">'
    b += '<path d="M196 110q30-46 88-56 26 10 8 26-16 6-10 20-22 8-20 26-16 4-24 22-26 6-42-38z"/><path d="M306 62q50-14 96 24 34 34 40 78-24 12-40-6-10 18-26 8 0-22-20-22-10 14-24 4 4-20-14-24-20-6-14-26 12-8 2-36z"/>'
    b += '<path d="M216 178q34-14 60 12 20 6 12 30-18 14-20 42-18 28-32 2-4-26-20-42-10-26 0-44z"/><path d="M348 222q30-16 58 6 18 20 2 38-34 12-58-8-12-20-2-36z"/></g>'
    b += '<circle cx="310" cy="190" r="137" fill="none" stroke="#fff" stroke-width="2.5" opacity=".8"/><ellipse cx="258" cy="106" rx="34" ry="13" fill="#fff" opacity=".35" transform="rotate(-32 258 106)"/>'
    b += _leaf(66, 330, -26, 1.15, "#8ADFC6") + _leaf(94, 334, 6, 1.35, "#A9E8D5") + _leaf(40, 334, -52, .9, "#B9E3F8")
    b += _leaf(590, 330, 24, 1.1, "#A9E8D5") + _leaf(612, 336, 50, .85, "#8ADFC6")
    b += _student(158, 268, 1.02, "#B9C9F7", "#FFC14D", "#2C2430", True)
    b += _student(424, 262, 1.12, "#FFCB57", "#F2A92E", "#2C2430", True, True)
    b += _student(494, 256, 1.12, "#F4F8FF", "#3D6FB6", "#1F2433")
    b += _student(562, 248, 1.2, "#3FA6DC", "#2B6CA8", "#2A2028") + "</g>"
    b += '<g fill="none" stroke="#6FC3F2" stroke-width="2.4" stroke-dasharray="2 7" stroke-linecap="round"><path d="M112 74Q230-34 360 58"/><path d="M200 48Q350-30 520 96"/><path d="M20 128q14-52 52-74"/></g>'
    b += '<path d="M52 44l44-22-16 40-10-13z" fill="#7CC8F5"/><path d="M96 22L70 49l-2 14-5-16z" fill="#4FAFEA"/>'
    b += '<path d="M588 34q3 14 14 17-11 3-14 17-3-14-14-17 11-3 14-17z" fill="#FFD56B"/><path d="M566 66q1 6 6 7-5 1-6 7-1-6-6-7 5-1 6-7z" fill="#FFE29A"/>'
    b += '<circle cx="112" cy="74" r="5" fill="#29B6F6"/><circle cx="520" cy="96" r="5" fill="#26C6A2"/>'
    return _img(_svg(640, 350, b), "gg-hero-img")


_ICONS = {
    "user": '<circle cx="12" cy="8" r="4.2" fill="{c}" stroke="none"/><path d="M4 20.5c0-5 3.5-7.3 8-7.3s8 2.3 8 7.3z" fill="{c}" stroke="none"/>',
    "spark": '<path d="M11 3q1.6 7.400 8 9-6.400 1.600-8 9-1.600-7.400-8-9 6.400-1.600 8-9z" fill="{c}" stroke="none"/><path d="M19 2.500q.6 2.700 3 3.300-2.400.6-3 3.300-.6-2.700-3-3.300 2.400-.6 3-3.300z" fill="{c}" stroke="none"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.300l3.400 2"/>',
    "heart": '<path d="M12 20S3.500 15 3.500 8.900A4.600 4.600 0 0 1 12 6.500a4.600 4.600 0 0 1 8.500 2.400C20.500 15 12 20 12 20z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    "users": '<circle cx="9" cy="8" r="3.600"/><path d="M2.500 20c0-4.500 2.800-6.600 6.500-6.600s6.500 2.100 6.500 6.600"/><path d="M15.500 4.800a3.400 3.400 0 0 1 0 6.500M18 14c2.300.8 3.700 2.700 3.700 6"/>',
    "chat": '<path d="M20.500 11.500a8 8 0 0 1-8.300 7.700c-1.300 0-2.500-.2-3.600-.7L3.500 20l1.600-4A7.400 7.400 0 0 1 3.900 11.500a8 8 0 0 1 8.300-7.700 8 8 0 0 1 8.300 7.700z"/><path d="M8.500 11.600h.01M12.200 11.600h.01M15.900 11.600h.01" stroke-width="2.400"/>',
    "calendar": '<rect x="3.500" y="5" width="17" height="15.500" rx="3"/><path d="M3.500 10h17M8 2.800v4M16 2.800v4"/><path d="M12 18s-2.800-1.700-2.800-3.500a1.500 1.500 0 0 1 2.800-.8 1.500 1.500 0 0 1 2.800.8C14.800 16.300 12 18 12 18z" fill="{c}" stroke="none"/>',
    "check": '<circle cx="12" cy="12" r="9.500" fill="{c}" stroke="none"/><path d="M7.800 12.300l2.900 2.900 5.600-6" stroke="#fff" stroke-width="2.200"/>',
    "campus": '<path d="M3 9.500L12 4l9 5.500zM5 20h14M6.500 10v9M10.200 10v9M13.800 10v9M17.500 10v9"/>',
    "food": '<path d="M4 11h16a8 8 0 0 1-16 0zM8 21h8M9 3.500c-1 1.500 1 2.500 0 4M13.500 3.500c-1 1.500 1 2.500 0 4"/>',
    "music": '<circle cx="7" cy="17.500" r="3"/><circle cx="17" cy="15.500" r="3"/><path d="M10 17.500V6l10-2.200v11.700"/>',
    "travel": '<path d="M21 3L3 10.500l6.500 3L12.500 20zM21 3L9.500 13.500"/>',
}
_ICONS["wave"], _ICONS["hobby"] = _ICONS["user"], _ICONS["heart"]


@lru_cache(None)
def icon(name, color=BLUE, cls="gg-ico"):
    return _img(_svg(24, 24, f'<g fill="none" stroke="{color}" stroke-width="1.800" stroke-linecap="round" stroke-linejoin="round">{_ICONS[name].replace("{c}", color)}</g>'), cls)
