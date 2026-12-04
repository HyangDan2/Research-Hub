# BRAND PROVENANCE — HD2Lab Research Hub

상태: **Phase 0 (Brand Audit) 산출물 — 완료**
워크오더: `WO-RESEARCH-HUB-R100` (Phase 0 — Brand Audit)
감사 수행일: 2026-12-04 (Asia/Seoul)
감사 대상 원본: `HyangDan2/HyangDan2.github.io` = `https://hyangdan2.github.io/`
감사자: Pickle (개발 대행) / 커밋 작성자 `HD2 <chunxiang2022@gmail.com>`

이 문서는 Research Hub가 **무엇을 어디서 가져왔고, 어떤 값을 그대로 써야 하며, 무엇을 하면 안 되는지**를
Phase 1 이후 작업이 추측 없이 따를 수 있도록 고정한다. 브랜드 색·로고 형태·테마 계약은 원본 CSS와
실측값 두 가지로 기록했으며, 둘이 다를 때는 실측값을 최신 사실로 본다.

---

## 1. 원본 기준 (Source of Truth)

| 항목 | 값 |
| --- | --- |
| 저장소 | `HyangDan2/HyangDan2.github.io` (public) |
| 배포 URL | `https://hyangdan2.github.io/` |
| 참조 브랜치 | `main` |
| **참조 Commit SHA** | **`6d9ab69cc8f8ce55013686eb55936883626c5b2e`** |
| 커밋 시각 | 2026-12-03 17:22:38 +0000 (2026-12-04 02:22 KST) |
| 커밋 메시지 | `chore(data): refresh the latest updates snapshot` |
| 확인 방법 | `gh api repos/HyangDan2/HyangDan2.github.io/commits/main --jq '.sha'` → 위 SHA, 이후 `git clone --depth 1` 로컬 검수 |

### 1.1 배포본과 `main`의 일치 확인

| 검사 | 결과 |
| --- | --- |
| 라이브 `https://hyangdan2.github.io/` HTTP | 200, 22,431 bytes |
| 라이브 `index.html` SHA-256 | `f04af85f217821d95dc696b8e83f63909fb3381d62fac0e9de4eddf4a69f7624` |
| 로컬 `main`의 `index.html` SHA-256 | `f04af85f217821d95dc696b8e83f63909fb3381d62fac0e9de4eddf4a69f7624` (동일) |
| 라이브 `/assets/hd2-theme.css` | 200, 3,135 bytes |

→ **감사 대상은 라이브 화면과 `main` `6d9ab69`가 같은 상태**임을 확인했다. 기준 화면 캡처도 라이브에서 떴다.

### 1.2 Research Hub 배포 경로 상태 (2026-12-04 확인)

| 검사 | 결과 | 의미 |
| --- | --- | --- |
| `https://hyangdan2.github.io/Research-Hub/` | **404** | 하위 경로가 비어 있음 = 기존 사이트와 충돌 없음 |
| `gh api repos/HyangDan2/Research-Hub` | **404 Not Found** | 원격 저장소 미생성 (워크오더 전제와 일치) |
| `https://hyangdan2.github.io/nav-catalog.js` | 200, 8,136 bytes | 공통 내비 카탈로그가 origin 루트에서 서비스 중 |

이번 Phase 0는 원격 저장소 없이 로컬(`/workspace/work/Research-Hub`, `main`)에서만 수행했다.
따라서 본 문서의 어떤 항목도 "배포 완료"를 뜻하지 않는다.

---

## 2. 가져온 공식 정적 자산

원본에서 **바이트 단위로 동일하게** 복사해 Phase 1이 즉시 재사용할 수 있게 보존했다.
보존 위치: `public/assets/hd2lab/`

| 원본 경로 (`6d9ab69`) | 보존 경로 | 크기 | SHA-256 (앞 16자) | 용도 |
| --- | --- | --- | --- | --- |
| `assets/favicon.svg` | `public/assets/hd2lab/favicon.svg` | 256 B | `5bef6e8ebe6f54d1` | 주 favicon (SVG, 벡터 Skew Mark) |
| `assets/favicon-32x32.png` | `public/assets/hd2lab/favicon-32x32.png` | 713 B | `005a29feb2d4af1e` | 32×32 PNG favicon |
| `favicon.ico` (루트) | `public/assets/hd2lab/favicon.ico` | 5,485 B | `55007328d3660baa` | 브라우저 호환 ICO (16·32·48·64 4종 포함) |
| `assets/hd2-theme.css` | `public/assets/hd2lab/hd2-theme.css` | 3,135 B | `d040e9a4efcead31` | 공식 Light/Dark 슬라이드 스위치 스타일 |
| `assets/hd2-theme.js` | `public/assets/hd2lab/hd2-theme.js` | 6,200 B | `1a2fb1a70c710f45` | 공식 Theme Runtime |
| `assets/hd2-share.css` | `public/assets/hd2lab/hd2-share.css` | 2,799 B | `21d394c93740ec25` | 공통 공유 버튼·토스트 스타일 |
| `assets/hd2-share.js` | `public/assets/hd2lab/hd2-share.js` | 2,803 B | `f27bbd05603e6684` | 공통 공유 동작 |

복사 후 `cmp`로 7종 전부 원본과 동일함을 확인했다(2026-12-04).

### 2.1 함께 존재하나 이번에 복사하지 않은 자산 (참고)

| 파일 | 비고 |
| --- | --- |
| `assets/apple-touch-icon.png` | 180×180. iOS 홈화면 아이콘. Phase 1에서 `<link rel="apple-touch-icon">`에 필요하면 같은 방식으로 추가 복사 |
| `assets/favicon.png` | 512×512 PNG. 현재 Web-HQ `index.html`에서는 직접 링크하지 않음(마스터 원본 성격) |
| `assets/favicon.ico` | 2종(16·32)만 담긴 구버전. `index.html`이 참조하는 것은 **루트 `favicon.ico`(4종)** 이므로 루트 것을 채택했다 |
| `assets/LOGO.png`, `assets/about-logo.jpg` | 래스터 로고 이미지. Skew Mark의 CSS 정의를 대체하지 않는다 |
| `assets/beyond-*-desktop\|mobile.jpg` | V3 랜딩 배경 아트워크. Research Hub 대시보드에는 복제하지 않는다 |
| `assets/hq-hero.svg` | Web-HQ 홈 전용 히어로 일러스트 |

**주의:** 루트 `favicon.ico`와 `assets/favicon.ico`는 서로 다른 파일이다. Research Hub는 루트 것을 쓴다.

---

## 3. Design Token (Light / Dark)

출처: `style.css` `:root`(1~23행) 및 `[data-theme="dark"]`(29~46행). 2026-12-04 라이브 DOM에서
`getComputedStyle(document.documentElement)`로 실측해 값이 일치함을 확인했다
(`docs/qa/baseline/measurements.json` 의 `runs[].tokens`).

### 3.1 핵심 토큰

| Token | Light (Soft Iris) | Dark (Navy & Lavender) | 실측 일치 |
| --- | --- | --- | --- |
| `color-scheme` | `light` | `dark` | ✅ |
| `--bg` | `#FAFAFD` | `#0B1020` | ✅ |
| `--background` | `#FAFAFD` | `#0B1020` | ✅ |
| `--surface` | `#FFFFFF` | `#12192E` | ✅ |
| `--panel-soft` | `#F4F1FC` | `#1A2340` | ✅ |
| `--panel-raised` | `#F4F1FC` | `#1A2340` | ✅ |
| `--border` | `#E8E4F2` | `#253154` | ✅ |
| `--line-soft` | `#EFEBF7` | `#1E2947` | ✅ |
| `--text` | `#1D192B` | `#EEF2FF` | ✅ |
| `--text-body` | `#544E68` | `#C6D0E9` | ✅ |
| `--muted` | `#68627A` | `#94A3C4` | ✅ |
| `--text-secondary` | `#7C7690` | `#8494B6` | ✅ |
| `--accent` | `#8B6CE8` | `#A78BFA` | ✅ |
| `--accent-hover` | `#7655D9` | `#8B6CE8` | ✅ |
| `--accent-text` | `#6B4CD6` | `#C4B5FD` | ✅ |
| `--accent-soft` | `#F1ECFE` | `rgba(167, 139, 250, 0.14)` | ✅ |

워크오더 2장에 적힌 "현재 확인된 Light Theme 주요 값"(Background `#FAFAFD`, Surface `#FFFFFF`,
Panel Soft `#F4F1FC`, Border `#E8E4F2`, Text `#1D192B`, Accent `#8B6CE8`, Accent Text `#6B4CD6`)은
원본과 **전부 일치**한다. 추가로 `--text-body`, `--muted`, `--text-secondary`, `--line-soft`,
`--accent-hover`, `--accent-soft`까지 계승해야 원본과 같은 위계가 나온다.

### 3.2 상태·보조 토큰 (Research Hub의 상태 표시에 그대로 사용 가능)

`style.css` 508~512행에서 정의. 라이트/다크 모두 존재.

| Token | Light | Dark | 용도 |
| --- | --- | --- | --- |
| `--ok-soft` | `#E8F8EE` | `rgba(52, 211, 153, .14)` | 정상/검증 완료 배지 배경 |
| `--ok-text` | `#15803D` | `#6EE7A8` | 정상 배지 글자 |
| `--ok-dot` | `#16A34A` | `#34D399` | 상태 점 |
| `--heat-0` | `#F0EEF8` | `#1A2340` | 데이터 밀도 0단계 |
| `--heat-1` | `#DACFFF` | `rgba(167, 139, 250, .30)` | 1단계 |
| `--heat-2` | `#B5A1FE` | `rgba(167, 139, 250, .50)` | 2단계 |
| `--heat-3` | `#9378FD` | `rgba(167, 139, 250, .72)` | 3단계 |
| `--heat-4` | `#7C5CFC` | `#A78BFA` | 4단계 (최고) |

### 3.3 타이포그래피

| 토큰 | 값 |
| --- | --- |
| `--sans` | `system-ui, -apple-system, BlinkMacSystemFont, "Pretendard", "Segoe UI", Roboto, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif` |
| `--mono` | `ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Consolas, monospace` |

- 웹폰트 로딩 없음(외부 CDN 의존 0). Pretendard는 **설치된 경우에만** 쓰이는 시스템 스택 선두 항목이다.
- 원본에서 쓰는 굵기: `800`(워드마크·큰 수치), `700`(현재 항목), `650`(드로어 항목), `600`(내비 탭·버튼),
  `550`(드로어 하위 항목), `500`(푸터·배지). Research Hub도 이 굵기 단계를 벗어나지 않는다.
- 자간: 워드마크 `-1.5px`, 내비 `-0.01em`, 드로어 `-0.015em`, 모노 라벨은 `0.11em~0.16em` 양수.

### 3.4 공간·모서리·그림자 규격

| 항목 | 값 |
| --- | --- |
| 컨텐츠 폭 | `min(100% - 96px, 1344px)` → ≤900px `min(100% - 48px, 1344px)` → ≤650px `min(100% - 36px, 1344px)` |
| 헤더 높이 | 88px (≤650px 68px) |
| Radius 스케일 | `999px`(pill) · `14px`(패널/카드) · `12px`(드롭다운 패널·허브 카드) · `10px`(버튼·닫기) · `9px`(드로어 항목) · `8px`(드롭다운 링크·서브 항목) · `7px`(툴팁) · `6px`(히트 셀) |
| 그림자 | 카드 `0 1px 2px rgb(29 25 43 / 4%)` · 드롭다운 `0 20px 46px rgb(29 25 43 / 16%)` (다크 `0 22px 50px rgb(0 0 0 / 54%)`) · 드로어 `-20px 0 50px rgb(29 25 43 / 18%)` (다크 `-20px 0 60px rgb(0 0 0 / 56%)`) |
| 포커스 링 | `outline: 3px solid var(--accent); outline-offset: 5px;` (`a:focus-visible`, `button:focus-visible`) |
| 모션 | 0.16~0.3s, 패널 계열은 `cubic-bezier(.22, 1, .36, 1)`; `prefers-reduced-motion: reduce`에서 전부 해제 |

---

## 4. 공식 로고 (Skew Mark)와 Brand Lockup

### 4.1 원본 정의 (CSS 기하 — 그대로 이식해야 하는 값)

출처: `style.css` 101~119행. 로고는 이미지가 아니라 **CSS 두 겹 사각형**이다.

```css
/* HD2Lab Skew Mark - Exact geometry matching hd2lab.duckdns.org */
.mark {
    display: inline-block;
    width: 17px;
    height: 22px;
    border: 3px solid var(--accent);
    transform: skewY(-23deg);
    position: relative;
    flex-shrink: 0;
}
.mark:after {
    content: '';
    position: absolute;
    inset: 4px -8px -7px 4px;
    border: 2px solid var(--accent);
}
/* 드로어 제목용 축소형 */
.mark-sm { width: 12px; height: 15px; border-width: 2px; }
.mark-sm:after { inset: 3px -6px -5px 3px; border-width: 1.5px; }
```

| 기하 요소 | 값 | 실측 (라이브 1440×900) |
| --- | --- | --- |
| 박스 | 17 × 22 px | `17 × 29.22` (skew 적용 후 bounding box) |
| Skew 각도 | `skewY(-23deg)` | `matrix(1, -0.424475, 0, 1, 0, 0)` = tan(-23°) |
| 외곽선 | `3px solid var(--accent)` | `3px solid rgb(139, 108, 232)` (light) / `rgb(167, 139, 250)` (dark) |
| 내부 사각형 | `inset: 4px -8px -7px 4px`, `2px solid var(--accent)` | 동일 |
| Accent 연동 | `var(--accent)`만 사용 | 테마 전환 시 자동 변경 확인 |
| 축소형 | 12×15, 2px / 내부 1.5px | 드로어 헤더에서 사용 |

- **별도 SVG 로고 파일을 만들지 않는다.** `assets/favicon.svg`는 같은 기하를 64×64 캔버스에
  옮긴 파비콘용이며(`rect rx=12` 배경 + `stroke-width=4` 두 겹 path), 헤더 락업을 대체하지 않는다.
- Accent 이외의 색을 로고에 직접 넣지 않는다. 다크 모드 대응도 `--accent` 교체만으로 끝난다.

### 4.2 Brand Lockup

원본 마크업(공통):

```html
<a class="brand" href="./" aria-label="HD2Lab Web-HQ home">
    <span class="mark" aria-hidden="true"></span>
    <span class="brand-name">HD2Lab</span>
    <em>Web-HQ</em>
</a>
```

Research Hub에서는 접미어만 바뀐다: **`[Official HD2Lab Mark] HD2Lab | Research Hub`**
→ `<em>Research Hub</em>`.

| 요소 | 데스크톱 | ≤650px | ≤420px | ≤380px |
| --- | --- | --- | --- | --- |
| `.brand` | `inline-flex`, `gap:12px`, `font-weight:800`, `font-size:25px`, `letter-spacing:-1.5px`, `white-space:nowrap` | `min-height:42px`, 22px | — | — |
| `.brand-name` | 25px / 800 / -1.5px | 22px | 21px | 21px |
| `.brand em` (접미어) | 12px / 400 / `color:var(--muted)`, `border-left:1px solid #D4CCE8`, `padding-left:13px` | `padding-left:10px` | 10px / `padding-left:8px` | `display:none` |

- 다크 모드: `.brand em`의 구분선만 `#344472`로 고정(`[data-theme="dark"] .brand em`).
- 실측: 데스크톱 락업 전체 `186.92 × 29`px, 모바일(390) `99.36 × 42`px (접미어 숨김 상태).
- 락업 안에서 마크와 워드마크 사이 간격은 `gap:12px` 하나로만 결정된다. 임의 마진을 추가하지 않는다.

### 4.3 헤더 크롬

| 상태 | Light | Dark |
| --- | --- | --- |
| 배경 | `rgb(250 250 253 / 88%)` + `backdrop-filter: blur(14px)` | `rgb(11 16 32 / 88%)` |
| 하단 경계 | `1px solid var(--border)` | 동일 토큰 |
| 위치 | `position: sticky; top: 0; z-index: 10` | 동일 |
| 내부 | `min-height:88px`, `justify-content:space-between`, `gap:32px` | 동일 |

**중요(오판 방지):** 라이브 랜딩에서 헤더 배경이 투명하게 보이는 것은 `v3.css` 722행의
`body .site-header { background: transparent; border-bottom: 0; backdrop-filter: none; }`
때문이다. 이것은 **V3 랜딩 전용 오버라이드**이며, 실측에서도 `background-color: rgba(0,0,0,0)`,
`border-bottom-width: 0px`로 나왔다. Research Hub는 업무형 대시보드이므로 **`style.css`의 기본
헤더 크롬(불투명 88% + blur + 하단 경계)을 기준으로 삼고, 랜딩용 투명 오버라이드를 복제하지 않는다.**

내비게이션 붕괴점: `≤930px`에서 `.header-nav` 숨김 + `.menu-button` 표시(44×44, radius 10px,
`1px solid var(--border)`, `background:var(--surface)`).

---

## 5. Theme Runtime 계약 (BRAND-04)

출처: `assets/hd2-theme.js`(184행), `assets/hd2-theme.css`(122행), 각 페이지 `<head>` 1줄 인라인 스크립트.

### 5.1 필수 계약 — 전부 원본 그대로

| 계약 | 값 / 동작 | 확인 |
| --- | --- | --- |
| 저장 키 | `localStorage['hd2-theme']` (`'light' \| 'dark'`) | 코드 + 실측 |
| 적용 속성 | `document.documentElement[data-theme]` = `light` \| `dark` | 실측 |
| 기본값 | `light` (저장값이 없거나 손상 시) | 실측 |
| 전역 API | `window.HD2Theme.key / .get() / .set(theme) / .toggle()` | 실측: `key='hd2-theme'`, 네 멤버 존재 |
| 반환값 | `set`/`toggle`은 정규화된 `'light'`/`'dark'` 반환 | 실측 |
| 이벤트 | `window`에 `CustomEvent('hd2-theme-change', { detail: { theme } })` | 실측: `detail.theme='dark'` |
| 저장 여부 옵션 | `set(theme, { persist: false })` | 코드 |
| 탭 간 동기화 | `storage` 이벤트로 동일 origin의 다른 탭/페이지에 전파 | 실측: 양방향 모두 동기화 |
| 테마 메타 | `<meta name="theme-color">`를 `#0B1020`(dark) / 페이지 원래 값(light, Web-HQ는 `#FAFAFD`)으로 갱신 | 실측 |
| 무깜빡임 | `<head>`에서 CSS·JS보다 먼저 인라인 스크립트로 속성 적용 | 아래 스니펫 |

### 5.2 무깜빡임 인라인 스크립트 (원본과 동일하게 `<head>` 최상단부에 배치)

```html
<!-- HD2Lab shared theme: applies the stored hd2-theme before first paint (no flash) -->
<script>try{var h=localStorage.getItem('hd2-theme');document.documentElement.setAttribute('data-theme',h==='dark'?'dark':'light');}catch(e){document.documentElement.setAttribute('data-theme','light');}</script>
<link rel="stylesheet" href="/assets/hd2-theme.css?v=20261124-switch" />
<script src="/assets/hd2-theme.js?v=20261124-share" defer></script>
```

Research Hub는 서브패스 배포이므로 위 `href`/`src`를 **base 경로 기준**(예:
`/Research-Hub/assets/hd2lab/hd2-theme.css`)으로 바꿔 쓴다. 인라인 스크립트 내용 자체는 바꾸지 않는다.

### 5.3 Theme Switch (공식 Sun/Moon 슬라이드) — 새로 설계 금지

`hd2-theme.js`가 `button#hd2ThemeToggle.hd2-theme-switch`를 **스스로 생성·주입**한다.
Research Hub는 버튼을 직접 마크업하지 않고 **호스트 슬롯만 제공**한다.

| 항목 | 값 |
| --- | --- |
| 호스트 탐색 | `document.querySelector('[data-hd2-theme-slot]')` **우선**, 없으면 `.header-actions` |
| 주입 위치 | 호스트의 **첫 자식 앞**(`insertBefore(el, host.firstChild)`) |
| 헤더 없음 | `body` 끝에 `.is-floating`(우하단 고정, z-index 60, 안전영역 반영) |
| 외형 | 캡슐 `56×28` + 테두리 1px = **외곽 58×30**, `border-radius:999px` |
| 썸 | 지름 24px, `top/left:2px`, 다크에서 `translateX(28px)` |
| 아이콘 | sun/moon SVG 13×13, `stroke-width:2`, sun `left:7px`, moon `right:7px` |
| 색 (light) | 배경 `#EFEBF7`, 테두리 `#DBD3EE`, sun `#6B4CD6`, moon `#A79FBB` |
| 색 (dark) | 배경 `#1B2440`, 테두리 `#344472`, 아이콘 `#7C8AB3`, moon `#4A2FB0` |
| 호버/포커스 | 호버 테두리 `#A78BFA`, `:focus-visible` `2px solid #A78BFA` offset 3px |
| 접근성 | 호스트가 있을 때 `role="switch"` + `aria-checked`, 없으면 `aria-pressed`; `aria-label`/`title`은 `<html lang>`에 따라 한국어/영어 |
| 터치 영역 | `::after`로 상하 8px·좌우 6px 확장 |

실측: 데스크톱 우상단 `58×30` at (1334, 29), `class="hd2-theme-switch is-docked"`, `role="switch"`,
`aria-label="Switch to dark mode (Navy & Lavender)"` → 테마 전환 후 `aria-checked="true"`로 갱신됨.

### 5.4 실측 검증 결과 (2026-12-04, Playwright/Chromium)

`docs/qa/baseline/measurements.json` → `themeContract`

| 시나리오 | 결과 |
| --- | --- |
| 초기(저장값 light) | `get()` → `light` |
| `set('dark')` | `data-theme=dark`, `localStorage=dark`, 이벤트 `dark`, `aria-checked=true` |
| `toggle()` | `light`, `localStorage=light`, `theme-color=#FAFAFD` |
| 새로고침 | `data-theme=light` 유지 |
| 다른 탭 A→dark | 탭 B `dark` (동기화 ✅) |
| 다른 탭 B→light | 탭 A `light` (동기화 ✅) |
| 4개 캡처 런 | desktop/mobile × light/dark 전부 의도한 테마로 렌더, `meta theme-color`도 쌍으로 일치 |

### 5.5 같은 origin 전제 (BRAND-04 조건)

`hyangdan2.github.io` 아래 모든 경로는 **동일 origin**이므로 `localStorage`가 자동 공유된다.
따라서 Web-HQ(루트) ↔ Research Hub(`/Research-Hub/`) 사이 테마 유지가 **추가 코드 없이** 성립한다
(위 5.4의 탭 간 동기화가 근거). 다른 origin·다른 도메인 간 공유는 전제하지 않는다.

---

## 6. 공유 UI 계약 (Share)

출처: `assets/hd2-share.css` / `assets/hd2-share.js` + `style.css` 52~61행(색 변수).

필요 마크업 2개(원본 291행 인덱스와 동일한 id/클래스):

```html
<button class="hd2-share" id="share-toggle" type="button" aria-label="Share this page" title="Share this page">
  <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <circle cx="18" cy="5.5" r="2.6"/><circle cx="6" cy="12" r="2.6"/><circle cx="18" cy="18.5" r="2.6"/>
    <path d="M8.35 10.75 15.65 6.75"/><path d="M8.35 13.25 15.65 17.25"/>
  </svg>
</button>
<div class="hd2-share-toast" id="share-toast" role="status" aria-live="polite"></div>
```

| 항목 | 값 |
| --- | --- |
| 버튼 | 48px 원형, `position:fixed`, `right/bottom: max(16px, safe+16) / max(18px, safe+18)`, z-index 60 |
| 색 변수(페이지가 제공) | `--hd2-share-bg:#7C5CFF`, `--hd2-share-fg:#FFFFFF`, `--hd2-share-hover-bg:#8B6CE8` |
| 그림자 | 기본 `0 10px 24px rgba(124,92,255,.38)`, 다크는 `style.css`가 별도 그림자 지정 |
| 아이콘 | 21×21, `stroke-width:1.9` |
| 토스트 | 버튼 왼쪽(`right: max(76px, …)`, `bottom:25px`), z-index 61, `#1D192B` / 다크 `#241E38`+`1px #3B3358`, radius 10px, 12.5px/600, 2.2초 표시 |
| 동작 | Web Share API 있으면 `navigator.share({title,url})`, `AbortError`(사용자 취소)은 오류 아님 → 실패 시 클립보드 복사 |
| 폴백 문구 | `<html lang>` 기준 `"링크가 복사되었어요"` / `"Link copied"` |

**주의:** `hd2-share.css`는 색을 스스로 정의하지 않는다. 색 변수를 페이지 CSS(`style.css` 해당 블록)에서
제공하지 않으면 버튼이 기본값으로만 그려진다. Research Hub는 위 3개 변수 + 다크 그림자 2개를
`styles/`의 브랜드 토큰 파일에 함께 선언한다.

---

## 7. 공통 내비게이션 규약 (`nav-catalog.js`)

출처: `nav-catalog.js` (origin 루트, 8,136 B, 라이브 200).

| 항목 | 내용 |
| --- | --- |
| 목적 | Apps/Play 하위 메뉴를 `ApplicationHub/data/apps.json`, `GameHub/data/games.json` 정본과 동기화 (6대 허브 공통) |
| 대상 셀렉터 | 데스크톱 `[data-nav-group="apps"\|"play"] .nav-dropdown-panel a.nav-dropdown-link`, 드로어 `[data-drawer-group="apps"\|"play"] .drawer-sub-inner\|.drawer-sub a.drawer-subitem`, 개수 `[data-nav-catalog-count="apps"\|"play"]` |
| 필터/정렬 | 공개 앱(`status==='published'`), 게임은 초안 제외, `sortOrder` → `id` 순 |
| 현재 항목 표시 | 목적지 경로가 현재 페이지면 `.is-current` + `aria-current="page"` |
| 캐시 | **`sessionStorage['hd2lab_nav_catalog_v1']`, 5분**, 같은 origin이면 허브 간 공유 |
| 안전장치 | `hyangdan2.github.io`가 아닌 호스트에서는 조기 반환(로컬 프리뷰·CI는 정적 마크업 유지), `?navcatalog=force` 또는 `#navcatalog=force`로 강제 |
| 실패 시 | fetch 실패/차단 시 기존 정적 링크를 그대로 둔다 |

**Research Hub 적용 판단 (기록):** Research Hub의 상단 메뉴는 워크오더 UI-02의 6개 Workspace
(Overview/Research/Benchmarks/Publications/Evidence/Roadmap)이므로 Apps/Play 카탈로그를 쓰지 않는다.
따라서 `nav-catalog.js`를 **로드하지 않는다.** 이 파일은 Web-HQ에 "Research" 진입 항목을 추가하는
DEPLOY-02 작업에서, 그 항목이 Web-HQ의 기존 데스크톱/드로어 클래스 계약을 깨지 않는지 확인하는
참조 규약으로만 쓴다. (카탈로그 스크립트는 Apps/Play 그룹만 건드리며, 그 외 링크는 손대지 않는다.)

---

## 8. 주요 컴포넌트 규격 (원본 일치 대상, BRAND-05)

| 컴포넌트 | 원본 규격 |
| --- | --- |
| Header | §4.3 (88/68px, sticky, 88% 배경 + blur 14px, 1px 하단 경계) |
| Brand Lockup | §4.1~4.2 (CSS Skew Mark + 25px/800 워드마크 + 12px 접미어) |
| Tab (내비 탭) | `.nav-tab`: `min-height:38px`, `padding:6px 13px`, `radius:999px`, 13.5px/600, `--text-body`; 현재/호버는 `--accent-text` 글자 + `--accent-soft` 배경 + `--border` 테두리 |
| Dropdown | 패널 `min-width:198px`, `padding:7px`, `radius:12px`, `background:var(--surface)`, 1px `--border`; 항목 `padding:9px 12px`, `radius:8px`, 13.5px/600, 앞 5px 점 |
| Button | 기본 `.menu-button` 44×44, `radius:10px`, `1px solid var(--border)`, `background:var(--surface)`, 호버 시 `--accent` 테두리 + `--accent-soft` 배경 |
| Drawer | `.mobile-drawer`: 우측 고정, `width:min(320px, 84vw)`, `background:var(--surface)`, `border-left:1px solid var(--border)`; 백드롭 `rgb(29 25 43/36%)`+blur 4px (다크 `rgb(4 7 16/68%)`); 항목 `min-height:46px`, `radius:9px`, 15px/650, 현재 항목 `inset 2px 0 0 var(--accent)` |
| Modal / Dialog | 대표 사례 `.updates-drawer`(`role="dialog" aria-modal="true"`): `width:min(440px,100%)`, 전체 높이, `padding:26px`, `border-left:1px solid var(--v3-drawer-border)`, `transform:translateX(102%)` → `.is-open`, 전환 `0.36s cubic-bezier(.22,1,.36,1)`, `overscroll-behavior:contain`; 닫기 버튼 40×40 radius 10px |
| Card / Panel | `border:1px solid var(--border)`, `radius:14px`, `background:var(--surface)`, `box-shadow:0 1px 2px rgb(29 25 43/4%)` (다크 `rgb(0 0 0/34%)`) |
| Footer | `border-top:1px solid var(--border)`; 랜딩 푸터는 `--mono` 9.5px / `letter-spacing:.11em` / `text-transform:uppercase` / `color:var(--v3-muted)`, 구분자 `opacity:.42`; 일반 푸터는 `min-height:86px`, 13px, `--text-secondary` |
| Theme Switch | §5.3 (58×30 캡슐, 24px 썸, sun/moon 13px) |
| Share UI | §6 (48px 원형 `#7C5CFF`) |
| Favicon | `assets/favicon.svg` + `assets/favicon-32x32.png` + 루트 `favicon.ico`, apple-touch는 180×180 |

---

## 9. 배포 경로와 서브패스 제약 (위험 지점)

| 항목 | Web-HQ (원본) | Research Hub (대상) |
| --- | --- | --- |
| URL | `https://hyangdan2.github.io/` (user site 루트) | `https://hyangdan2.github.io/Research-Hub/` (project site) |
| 자산 경로 | `/assets/...` **루트 절대 경로** | ❌ 루트 절대 경로 금지 → `/Research-Hub/...` 또는 base 상대 경로 |
| Pages 소스 | legacy **branch source(main)** + Jekyll(`_config.yml`은 제외 목록만; 빌드 없음) | 워크오더 DEPLOY-01대로 **Actions → Pages** 배포, Vite `base: '/Research-Hub/'` |
| 빌드 | 없음 (`package.json`, CI 없음) | Node 빌드 + 타입체크/테스트/스키마 검증 후 배포 |
| 현재 상태 | 정상 200 | **404 (미배포)** |

- `hd2-theme.js`, `hd2-share.js`는 자체 경로를 참조하지 않으므로 어느 하위 경로에 두어도 동작한다.
  깨지는 것은 **페이지가 직접 쓴 `/assets/...` 링크**뿐이다.
- `localStorage`(테마)와 `sessionStorage`(내비 카탈로그 캐시)는 origin 단위이므로 하위 경로와 무관하게 공유된다.
- 해시 라우팅(`#/research/R-001`)은 서버 경로 해석이 필요 없어 서브패스·새로고침에 안전하다.
- 로컬 프리뷰는 `python3 -m http.server`(HARNESS_GUIDE §3) 방식으로 확인하고, `nav-catalog.js`는
  로컬 호스트에서 조기 반환이므로 카탈로그 동작을 보려면 `?navcatalog=force`가 필요하다.

---

## 10. 금지사항 (위반 시 Release Ready 보고 불가)

워크오더 P0에서 명시된 것 + 이번 감사에서 확인한 함정을 함께 고정한다.

**브랜드**
1. Orbit·Flask·Brain 등 일반 아이콘으로 로고 대체 금지.
2. AI 생성 로고·이미지로 브랜드 대체 금지.
3. 기존 Skew Mark의 각도(-23deg)·테두리 두께(3px/2px)·비율(17:22)·내부 inset 임의 변형 금지.
4. 새 브랜드 컬러 도입 금지(Teal/Cyan 컨셉 폐기 유지). 차트 팔레트도 `--accent` 계열과 무채색 위계 안에서만.
5. `HD2Lab` 명칭·`Beyond Dimensions.` 슬로건 임의 변경 금지. Research Hub 전용 신규 심볼 제작 금지.
6. 원본을 눈대중으로 모방 금지 — 값은 이 문서의 표 또는 원본 파일에서 가져온다.

**테마**
7. 테마 전환 버튼을 새로 설계하지 않는다(공식 Sun/Moon 슬라이드만 사용).
8. 두 번째 테마 키를 만들지 않는다. `analysis.html`의 `localStorage['analysis-theme']`와
   `.icon-btn` 토글(◐)은 **레거시 예외**이며 계승 대상이 아니다. Web-HQ 안에서도 `/`와 `/about/`만
   공식 런타임을 쓰고 분석 페이지는 별도 체계다.
9. 기본값을 `light`가 아닌 값으로 바꾸지 않는다. 초기 렌더에서 테마 플래시를 만들지 않는다(§5.2 인라인 스크립트 필수).

**레이아웃/자산**
10. V3 랜딩 전용 스타일(`--v3-*` 아트워크·투명 헤더·허브 카드 스트립)을 대시보드에 복제 금지.
11. 랜딩 전용 Layout CSS/배경 아트워크를 무분별하게 복제 금지(공식 아트워크는 Overview 또는 제한된 장식에만 선택적으로).
12. `style.css`/`v3.css` 전체를 그대로 끌어와 대시보드에 덮어쓰지 않는다 — 필요한 규격만 토큰·컴포넌트 단위로 재선언한다.

**데이터/연구 무결성 (BENCH-03)**
13. 가상 벤치마크 수치를 실측값으로 표시 금지, 결측값 0 변환 금지, 미완료 실험을 성공으로 표시 금지,
    임의 Intelligence Gain/Overall Score 생성 금지, 상이 조건을 동일 조건으로 표시 금지, 유리한 결과만 선택 공개 금지.
14. 측정 전 Radar Polygon 생성 금지 — 빈 격자 + `Benchmark Pending`, 미측정값은 `null`/`N/A`.
15. 합성 Fixture는 테스트 환경에만 두고 실제 연구 데이터와 물리적으로 분리.
16. GitHub Pages에 올라가는 모든 것은 공개 자료 — 키·토큰·비공개 저장소 URL·내부 경로·미승인 로그 금지(XSS 방어 포함).

---

## 11. Phase 1 재사용 지침

**그대로 사용 (바이트 동일)**
- `public/assets/hd2lab/`의 7종. 수정·리포맷·최적화 금지. 원본 갱신 시 이 문서의 SHA와 함께 갱신.

**페이지에서 다시 선언해야 하는 것 (원본 파일에 없음)**
- Design Token(`:root` / `[data-theme="dark"]`) — §3.1·3.2 전체.
- Brand Lockup CSS — `.brand`, `.brand-name`, `.brand em`, `.mark`, `.mark:after`, `.mark-sm` 및 §4.2 반응형 3구간.
- Share 색 변수 — `--hd2-share-bg/-fg/-hover-bg` + 다크 그림자 2종.
- `<meta name="theme-color" content="#FAFAFD">` 및 OG/파비콘 링크.

**호스트 슬롯 제공 (테마 스위치 자동 주입용)**
- 헤더 우측에 `class="header-actions"`(또는 `data-hd2-theme-slot`)을 두고, 그 첫 자식 앞에 스위치가 들어올 공간을 비워 둔다.

**배포 시 필수**
- `base: '/Research-Hub/'`, 모든 정적 자산 링크는 base 기준. §9 참조.

---

## 12. 기준 화면 캡처 (Phase 0 산출물)

- 수집: 라이브 `https://hyangdan2.github.io/` (2026-12-04 22:39 KST), Playwright 1.65.0 / Chromium headless 1254,
  `deviceScaleFactor: 2`, 테마는 `localStorage['hd2-theme']` 프리셋 후 로드, 폰트·스위치 안정화 1.8초 대기.
- 스크립트: `scripts/capture-webhq-baseline.mjs` (재실행 가능)
- 위치: `docs/qa/baseline/`

| 뷰포트 | 테마 | 전체 화면 | 헤더(락업+스위치) | 락업 클로즈업 |
| --- | --- | --- | --- | --- |
| 1440×900 | Light | `webhq-desktop-light.png` (4,456,289 B) | `webhq-desktop-light-header.png` | `webhq-desktop-light-brand.png` |
| 1440×900 | Dark | `webhq-desktop-dark.png` (4,170,833 B) | `webhq-desktop-dark-header.png` | `webhq-desktop-dark-brand.png` |
| 390×844 | Light | `webhq-mobile-light.png` (1,790,248 B) | `webhq-mobile-light-header.png` | `webhq-mobile-light-brand.png` |
| 390×844 | Dark | `webhq-mobile-dark.png` (1,545,395 B) | `webhq-mobile-dark-header.png` | `webhq-mobile-dark-brand.png` |

함께 저장: `docs/qa/baseline/measurements.json` — 뷰포트×테마별 토큰 실측값, 락업/헤더/스위치/탭/메뉴 버튼
치수, `HD2Theme` API 존재·키, 테마 계약 시나리오 결과.

캡처에서 확인한 사실:
- 4개 런 모두 의도한 테마로 렌더되었고 `meta[name=theme-color]`도 `#FAFAFD`/`#0B1020`으로 쌍을 이뤘다.
- 랜딩은 `document.scrollHeight == innerHeight` (데스크톱 900/900, 모바일 844/844) — 원본 자체가 스크롤 없는 1화면이다.
- 390px에서 접미어(`Web-HQ`)는 숨고 마크+`HD2Lab`만 남으며, 스위치(58×30)와 메뉴 버튼(44×44)이 우측에 공존한다.

---

## 13. 검증 완료 / 미검증

**검증 완료**
- 참조 SHA 확정 및 라이브 배포본과 `main` `index.html` 해시 일치.
- 7종 자산 바이트 동일 복사.
- Light/Dark 토큰 전량 실측 일치.
- 락업 기하(skew -23°, 3px/2px, 17×22) 및 반응형 4구간 CSS 확인.
- 테마 계약 6항목(키·속성·기본값·API·이벤트·탭 동기화) 실측 통과, 무깜빡임 스크립트 존재 확인.
- `Research-Hub` 저장소·하위 경로 미사용 상태 확인.

**미검증 (Phase 1 이후 확인 항목)**
- iOS Safari / Android Chrome 실기기 렌더(특히 `backdrop-filter`, `100dvh`, safe-area).
- Pretendard 실제 로딩 여부(웹폰트 미탑재 — 설치 환경에 따라 폴백 폰트로 보인다).
- 원본 폰트/이미지의 라이선스 문서(저장소 내 라이선스 파일 없음) — 외부 배포 시 재확인 필요.
- 새 저장소의 GitHub Pages 설정(소스·도메인·Actions 권한)은 저장소 생성 후 확인.
- 테마 플래시의 시각적 무발생은 코드 경로로 확인했고, 프레임 단위 측정은 하지 않았다.

---

## 14. 변경 이력

| 날짜 | 내용 |
| --- | --- |
| 2026-12-04 | Phase 0 최초 작성. Web-HQ `6d9ab69` 기준, 자산 7종 보존, 토큰·계약·캡처 확보. |
