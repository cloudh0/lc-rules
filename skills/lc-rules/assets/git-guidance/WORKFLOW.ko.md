# Git 협업 워크플로

[English](./WORKFLOW.md) | 한국어

이 문서는 신규 개발자와 에이전트가 저장소의 일상적인 Git 흐름을 익히기 위한
안내서입니다. 프로젝트별 결정은 `BRANCHING.ko.md`에, 반드시 지켜야 할 안전
규칙은 `RULES.md`에 둡니다.

## 목차

- [기본 개념](#기본-개념)
- [모든 Git 작업 전](#모든-git-작업-전)
- [작업 전체 흐름](#작업-전체-흐름)
- [병합 방식 빠른 비교](#병합-방식-빠른-비교)
- [공통 브랜치 유형](#공통-브랜치-유형)
- [요청 예시](#요청-예시)

## 기본 개념

- 브랜치는 코드 협업과 통합을 관리합니다.
- development, staging, production은 배포 환경이며 반드시 브랜치와 일치하지는
  않습니다.
- 환경마다 다른 commit을 다시 build하기보다 검증한 동일 artifact를 환경별로
  승격하는 방식을 우선합니다.
- 개발자별 영구 브랜치가 아니라 작업·이슈별 브랜치를 만듭니다.
- 동시 작업 때문에 현재 working tree를 전환하기 위험하면 별도 worktree를
  사용합니다.

## 모든 Git 작업 전

1. `RULES.md`를 읽습니다.
2. `BRANCHING.ko.md`가 있으면 브랜치를 생성·전환·병합·삭제하기 전에 읽습니다.
3. 현재 branch, working tree 상태, 관련 remote, 의도한 base branch를 확인합니다.
4. 관련 없는 변경을 보존합니다. 작업이 섞이거나 손실될 수 있는 상황에서는
   브랜치를 전환하거나 파일을 폐기하거나 history를 재작성하지 않습니다.
5. 이 공통 안내와 `BRANCHING.ko.md`가 충돌하면 검토된 프로젝트별 정책을
   우선합니다.

## 작업 전체 흐름

### 1. 작업 선택

- issue, 범위, 완료 조건, 예상 base branch를 확인합니다.
- 작업이 feature, fix, hotfix, refactor, test, docs, chore, release, spike 중
  어디에 해당하는지 판단합니다.

### 2. 안전한 브랜치 생성 또는 재사용

- 프로젝트 정책에 따라 이름을 만듭니다. 일반적인 형식은
  `<type>/<issue-id>-<short-kebab-slug>`입니다.
- "A 작업 브랜치 생성해줘"처럼 유형이 없는 요청은 결과를 기준으로 자동
  분류합니다. 새 기능은 `feat`, 결함 수정은 `fix`, 운영 긴급 수정은 `hotfix`,
  동작 변경 없는 구조 작업은 `refactor`로 판단하고, 테스트·문서·관리·릴리스·
  조사 작업은 정책에 정의된 나머지 유형을 사용합니다.
- 둘 이상의 유형이 가능하면 추천 결과를 먼저 보여주고, 선택이 정책이나 릴리스
  흐름을 실질적으로 바꾸는 경우에만 질문합니다.
- 생성 전에 정확한 branch name과 base를 미리 보여줍니다.
- 기존 작업 브랜치는 같은 작업을 나타낼 때만 재사용합니다.
- 정책에서 자동 생성을 허용하면 안전 검사를 마친 뒤 브랜치를 생성하고
  전환합니다. 그렇지 않으면 개발자에게 확인합니다.

### 3. 구현과 검증

- 하나의 검토 가능한 결과에 브랜치를 집중합니다.
- 저장소의 코드, QA, 환경, 팀 규칙을 따릅니다.
- 필수 test, lint, type check, build, manual verification을 실행합니다.
- 변경에 필요한 문서, migration, 생성물, contract를 함께 갱신합니다.

### 4. 커밋 준비

- diff를 확인하고 해당 작업 파일만 stage합니다.
- secret, 임시 파일, cache, backup, 무관한 생성물을 제외합니다.
- 저장소 commit 형식에 따라 실제 변경 내용을 기록합니다.
- 프로젝트 정책에서 요구하지 않는 한 자동화 에이전트 attribution을 추가하지
  않습니다.

### 5. 브랜치 push

- 공개할 remote, branch, upstream, commit을 확인합니다.
- 명시적 요청 또는 확립된 자동화 정책이 있을 때만 push합니다.
- 검토된 정책이 현재 상황에 명시적으로 허용하지 않으면 공유 history를
  force-push하지 않습니다.

### 6. Pull Request 생성

- `BRANCHING.ko.md`에서 정한 base branch를 대상으로 합니다.
- 변경 내용, 이유, 위험, migration·rollout 영향과 필요한 rollback 계획을
  요약합니다.
- test와 검증 결과를 포함합니다.
- issue를 연결하고 필요한 owner·reviewer를 지정합니다.
- 필수 작업이나 검사가 남아 있으면 draft로 유지합니다.

### 7. 리뷰와 병합

- 리뷰 대화와 필수 검사를 해결합니다.
- 프로젝트 정책에 따라서만 rebase, update, merge queue를 사용합니다.
- 정해진 merge method를 사용하고 보호 검사를 우회하지 않습니다.
- `BRANCHING.ko.md`가 명시적으로 허용하고 호스팅 서비스가 강제하는 필수 조건을
  모두 통과한 경우, 지정된 메인 작업자·작업 책임자는 다른 reviewer 없이
  self-merge할 수 있습니다.
- 개발자는 기본 병합 담당자·리뷰 정책 밖의 수동 병합을 명시적으로 요청할 수
  있습니다. 충족하지 못한 정책 gate와 정확한 예외를 보여주고 확인받은 뒤,
  요청자의 권한과 호스팅 서비스가 강제하는 보호 규칙 안에서만 진행합니다.
- 같은 요청에 PR 생성과 병합이 모두 포함되거나, 검토된 정책이 gate 통과 후 자동
  병합 권한을 부여한 경우가 아니면 PR 생성 승인과 merge 승인을 구분합니다.

### 8. 병합 후

- 정책에서 허용하면 병합한 작업 브랜치를 삭제합니다.
- 관련 없는 변경을 버리지 않으면서 local ref와 worktree를 정리합니다.
- delivery pipeline이 검토된 commit 또는 artifact를 release 정책에 따라
  development, staging, production으로 승격하도록 합니다.
- 완료한 브랜치를 계속 연장하지 않고 후속 작업을 별도로 기록합니다.

## 병합 방식 빠른 비교

| 방식 | 결과 | 적합한 경우 | 주요 절충점 |
|---|---|---|---|
| Squash merge | Pull Request 전체를 base branch의 새로운 commit 하나로 합침 | 변경 하나당 되돌리기 쉬운 commit 하나를 원하는 대부분의 소·중규모 팀 | branch의 개별 commit이 base branch에 보존되지 않음 |
| Merge commit | branch commit을 보존하고 merge commit을 추가함 | 전체 branch 흐름과 정리된 개별 commit을 의도적으로 유지하는 팀 | main history가 복잡해짐 |
| Rebase merge | merge commit 없이 각 branch commit을 최신 base 위에 다시 적용함 | 개별 commit을 보존하면서 선형 history를 원하는 팀 | commit hash가 바뀌며 모든 commit이 의미 있게 정리되어야 함 |

기본 방식 하나를 `BRANCHING.ko.md`에서 선택합니다. 정책이 허용하거나 권한 있는
개발자가 검토된 예외를 확인한 경우에만 다른 방식을 사용합니다.

## 공통 브랜치 유형

| 유형 | 용도 |
|---|---|
| `feat` | 새로운 사용자·제품 기능 |
| `fix` | 결함 수정 |
| `hotfix` | 운영 긴급 수정 |
| `refactor` | 의도된 동작 변경 없는 구조 개선 |
| `test` | 테스트 전용 작업 |
| `docs` | 문서 전용 작업 |
| `chore` | 도구·설정·유지보수 |
| `release` | 릴리스 준비 또는 지원 버전 유지 |
| `spike` | 시간 제한 조사 |

## 요청 예시

```text
APP-123 로그인 복구 작업 브랜치를 저장소 Git 규칙에 맞게 만들어줘.
현재 작업을 검증하고 커밋해줘.
현재 작업 브랜치를 push해줘.
변경 요약과 테스트 결과를 포함해서 PR 만들어줘.
PR 리뷰 의견을 확인하고 수정해줘.
승인과 필수 검사가 완료됐는지 확인해줘.
정책에 따라 PR을 병합하고 브랜치를 정리해줘.
```

commit, push, Pull Request 생성, merge, branch 삭제, 호스팅 ruleset 변경은 서로
다른 작업입니다. 앞선 요청을 이후 작업에 대한 권한으로 확대해서 해석하지
않습니다. 단, 검토된 정책이 해당 작업을 명시적으로 위임한 경우는 예외입니다.
