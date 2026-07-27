# 브랜치 정책

[English](./BRANCHING.md) | 한국어

> 이 템플릿을 프로젝트에 작성하기 전에 모든 이중 중괄호 placeholder를 검토한 팀 결정으로
> 교체합니다.

## 선택한 전략

- 전략: `{{strategy}}`
- 기본 통합 브랜치: `{{default-base}}`
- 릴리스 모델: `{{release-model}}`
- 지원할 운영 버전: `{{supported-versions}}`

## 브랜치 생명주기

- 작업 브랜치는 `{{task-base}}`에서 생성합니다.
- 작업 브랜치 예상 수명은 `{{expected-lifetime}}`입니다.
- `{{worktree-condition}}`일 때 별도 worktree를 사용합니다.
- 병합된 브랜치는 `{{post-merge-delete-policy}}`에 따라 삭제합니다.

## 이름 규칙과 자동 분류

다음 형식을 사용합니다.

```text
{{branch-name-pattern}}
```

허용 유형: `{{allowed-types}}`.

"A 작업 브랜치 생성해줘"처럼 유형을 지정하지 않은 요청은 결과를 기준으로
자동 분류합니다.

- 새로운 기능 → `feat`
- 결함 수정 → `fix`
- 운영 긴급 수정 → `hotfix`
- 동작 변경 없는 구조 개선 → `refactor`
- 테스트 전용 작업 → `test`
- 문서 전용 작업 → `docs`
- 도구·유지보수 → `chore`
- 릴리스 준비 → `release`
- 시간 제한 조사 → `spike`

추론한 유형, 정확한 branch name과 base를 먼저 보여줍니다. 모호성이 릴리스 또는
리뷰 흐름을 실질적으로 바꿀 때만 질문합니다. 사용자가 제공한 안전한 이름,
유형, base는 자동 추론보다 우선합니다.

## Pull Request와 검사

- Pull Request 대상: `{{pr-target}}`
- 필수 reviewer·owner: `{{review-policy}}`
- 필수 검사: `{{required-checks}}`
- 대화 해결 규칙: `{{conversation-policy}}`
- draft 규칙: `{{draft-policy}}`

## 병합과 릴리스

- merge 방식: `{{merge-method}}`
- 병합 담당자: `{{merge-actor-policy}}`
- 메인 작업자·작업 책임자 self-merge: `{{self-merge-policy}}`
- 확인 후 허용할 수동 예외: `{{manual-merge-exception-policy}}`
- merge queue: `{{merge-queue-policy}}`
- release branch: `{{release-branch-policy}}`
- hotfix 흐름: `{{hotfix-policy}}`
- 배포 승인: `{{deployment-approval-policy}}`

선택한 정책을 기본값으로 적용합니다. 정책이 메인 작업자·작업 책임자에게
self-merge 권한을 부여했다면 해당 작업자는 적용되는 gate를 모두 통과한 뒤 다른
reviewer 없이 병합할 수 있습니다. 그 밖의 경우에도 권한 있는 개발자가 수동
예외를 요청할 수 있지만, 충족하지 못한 gate와 정확한 예외를 먼저 보여주고
확인받아야 하며 호스팅 서비스가 강제하는 보호 규칙은 우회하지 않습니다.

## 안전 규칙

- force-push: `{{force-push-policy}}`
- history rewrite: `{{history-rewrite-policy}}`
- branch 삭제: `{{branch-delete-policy}}`
- 보호 브랜치 직접 push: `{{direct-push-policy}}`
- 호스팅 서비스의 branch protection 또는 ruleset 변경은 별도 승인이 필요합니다.

## 명령 요청 흐름

1. "A 작업 브랜치 생성해줘" → 유형을 분류하고 이름과 base를 미리 보여준 뒤
   안전하면 생성하고 전환합니다.
2. "이 작업 커밋해줘" → 해당 작업 변경만 검증·stage한 뒤 commit합니다.
3. "현재 브랜치 push해줘" → remote, upstream, commit을 확인한 뒤 push합니다.
4. "PR 만들어줘" → 설정된 base를 대상으로 요약과 테스트 근거를 포함합니다.
5. "이 PR 병합해줘" → 승인, 검사, 병합 담당자 권한, 방식, 대상을 확인하고,
   허용 가능한 예외 요청이면 미리 보여주고 확인받은 뒤 병합합니다.
6. "브랜치 정리해줘" → 관련 없는 작업을 버리지 않으면서 정책에 따라 remote와
   local branch를 삭제하거나 유지합니다.
