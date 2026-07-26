# LC Rules

프로젝트에 `rules/` 라우터와 짧은 에이전트 안내를 안전하게 생성하는 Leecat Codex 플러그인입니다.

## 설치

Leecat Marketplace를 한 번 등록합니다.

```bash
codex plugin marketplace add cloudh0/lc-marketplace
```

그다음 필요한 플러그인만 설치합니다.

```bash
codex plugin add lc-rules@leecat
```

새 Codex 세션에서 다음처럼 요청합니다.

```text
$lc-rules 이 프로젝트에 rules를 초기화해줘
```

## 안전 원칙

- 실제 반영 전 변경 계획을 먼저 보여줍니다.
- 기존 `rules/` 파일의 내용이 다르면 덮어쓰지 않습니다.
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`는 LC Rules 마커 구간만 수정합니다.
- symlink 대상과 깨진 마커는 거부합니다.
- 반복 실행해도 안내 문구가 중복되지 않습니다.

## 직접 실행

플러그인을 설치하지 않고 저장소에서 스크립트를 직접 확인할 수도 있습니다.

```bash
python3 skills/lc-rules/scripts/init_rules.py --target /path/to/project
python3 skills/lc-rules/scripts/init_rules.py --target /path/to/project --apply
python3 skills/lc-rules/scripts/init_rules.py --target /path/to/project --check
```

## 라이선스

[MIT](LICENSE)
