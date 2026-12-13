+++
title = "무중단 마이그레이션 작업"
draft = false
date = 2026-11-30
weight = 6
slug = "oci-db-minio-migration"
project_group = "CI/CD"
category = "Infra · 개인 운영"
summary = "File in & Out과 한갓제주의 파일 저장소를 운영 중에 MinIO에서 Cloudflare R2로 전환하고, Callog는 R2에 연결했습니다. File in & Out의 운영 DB 전환에서는 쓰기 응답 121건을 새 DB와 대조했습니다."
description = "File in & Out은 롤링 배포로 파일 저장소를 MinIO에서 R2로 바꾸는 동안 94분간 실행한 k6 작업 14,760건이 모두 성공했습니다. 운영 DB 전환에서는 k6 요청 362건이 성공했고, 쓰기 응답 121건의 ID가 새 DB의 행과 일치했습니다. 데모 서비스인 Callog는 앱을 잠시 멈추고 공용 DB로 옮겼습니다."
assumption = "제 프로젝트(File in & Out, Callog, 한갓제주)를 많은 사람들이 이용하고 있다는 가정하에 무중단 마이그레이션 작업을 해봤습니다."
notice = "File in & Out과 Callog는 공용 MariaDB, 한갓제주는 기존 DB를 사용합니다. File in & Out과 한갓제주는 서비스를 멈추지 않고 MinIO에서 Cloudflare R2로 전환했고, Callog는 R2에 연결했습니다."
cover = { image = "images/projects/deploy-pipeline/deploy-pipeline.after.png", fit = "contain" }
period = "2026.11.25 ~ 2026.12.08"
team = "개인 운영"
troubleshooting_title = "트러블슈팅"
troubleshooting_in_content = true

[[troubleshooting]]
anchor = "hangat-photo-troubleshooting"
title = "Cloudflare 캐시를 우회해 특정 확장자의 첫 조회 실패를 해결했습니다"
kind = "한갓제주 · 저장소 전환 · 11월 30일"
architecture_image = "images/projects/deploy-pipeline/evidence/hangat-readback.png"
architecture_alt = "11월 30일 전환 k6 집계 - 기존 사진 읽기·사진 변경은 모두 성공, 변경 직후 읽기 338건 중 4건 실패"
architecture_label = "처음 실패 · 11월 30일 전환 중 k6 집계"
architecture_marks = "0,1,45,51"
cause_label = "처음 실패"
cause = "사진 변경 338건은 모두 성공했지만, 0.2초 뒤 사진을 다시 읽는 요청에서 HTTP 503이 네 번 발생했습니다. 네 건 모두 이전 버전과 새 버전이 함께 응답한 19.7초 안에 있었습니다."
investigation_label = "원인 좁히기"
investigation = """- **어느 버전이 받았나** · 실패한 읽기는 Ingress 로그에서 새 버전 파드로 간 것을 확인했습니다. 새 버전은 R2에서 사진을 찾습니다.
- **사진은 어디에 있었나** · 이전 버전이 MinIO에 쓴 사진은 실시간 복사로 약 1.6초 뒤에 R2에 들어갔습니다. 0.2초 뒤에 읽을 때는 R2에 아직 없었습니다.
- **왜 MinIO에서 가져오지 못했나** · R2에 없는 파일은 Sippy가 MinIO에서 가져와야 합니다. MinIO에만 있는 파일을 R2로 읽어 보니 AccessDenied로 거절됐고, Sippy를 끄자 '파일 없음'으로 바뀌었습니다. MinIO 쪽 계정과 권한에는 문제가 없었습니다.
- **원인** · MinIO 요청 기록에서 Sippy 계정의 요청이 서명 불일치(SignatureDoesNotMatch)로 거절된 것을 찾았습니다. Sippy에 입력한 비밀번호와 MinIO 계정의 비밀번호가 달랐습니다."""
solution_label = "첫 번째 해결"
solution = "Sippy가 쓰는 MinIO 계정의 비밀번호를 다시 설정해 두 값을 맞췄습니다. 이후 Sippy의 확인(HEAD) 요청은 통과했습니다."
followup_image = "images/projects/deploy-pipeline/evidence/sippy-ext-403-log.png"
followup_image_alt = "11월 30일 · MinIO 앞단 접근 로그 - 같은 내용의 파일인데 txt·json·html은 200, png·jpg·bin·csv는 403"
followup_image_label = "다시 생긴 문제 · 11월 30일 확장자별 원본 응답"
followup_marks = "0.5,33.9,29.6,18.9|0.5,90.8,28.5,4.8"
followup_label = "다시 생긴 문제와 이유"
followup = """비밀번호를 맞춘 뒤에도 작은 csv·jpg 파일을 R2에서 처음 읽는 요청은 같은 서명 불일치로 실패했습니다. 같은 내용의 파일을 확장자만 바꿔 시험하니 txt·json·html은 200, png·jpg·bin·csv는 403이었습니다.

첫 번째 해결은 비밀번호만 맞춘 것이었고, 남은 문제는 요청이 지나가는 경로에 있었습니다. Cloudflare는 MIME 형식이 아니라 확장자로 캐시 대상을 정하며, 기본 캐시 목록에 png·jpg·bin·csv는 있고 txt·json·html은 없습니다. 실패한 확장자와 캐시 대상 확장자가 정확히 겹쳐, 캐시 경로를 거친 요청이 MinIO의 서명 검증을 통과하지 못한 것으로 추정했습니다. 성공한 확장자에서는 Sippy가 확인(HEAD) 요청을 먼저 보냈고, 실패한 확장자에서는 바로 일반 GET을 보냈습니다."""
followup_solution_label = "두 번째 해결"
followup_solution = "MinIO 원본 주소로 가는 요청은 Cloudflare 캐시를 거치지 않도록 캐시 우회 규칙을 추가했습니다."
result_label = "재시험"
result = "재시험에서 txt·png·jpg·bin·csv 다섯 형식이 모두 첫 조회에 성공했습니다. 같은 확인 방법을 File in & Out 전환 전에도 사용했습니다. MinIO에만 있던 시험 파일을 R2에서 조회하고 원본과 SHA-256이 일치하는지 확인했습니다. [재시험 화면](#hangat-sippy-retest)"

[[troubleshooting]]
anchor = "db-rehearsal-errors"
title = "DB 전환 리허설의 실패 응답과 중복 저장 위험에 멱등성 키·요청 기한·1회 재시도로 대비했습니다"
kind = "File in & Out · DB 전환·재시작 리허설 · 12월 5일"
cause = """운영 전환 전에 같은 구성을 별도 네임스페이스에 만들어 DB 전환(회차 B)과 정리·재시작(회차 C)을 리허설했습니다. 두 회차 모두 데이터는 잃거나 겹치지 않았지만, 사용자가 받은 응답에 문제가 있었습니다.

**회차 B** · k6 요청 961건 중 2건이 HTTP 500이었습니다. 기존 DB의 세션 10개를 하나씩 종료한 0.73초 사이에 요청이 받은 풀 연결이 끊겼습니다. 앱 로그에는 거래를 시작할 때 서버가 연결을 닫았다는 오류가 남았습니다. 연결 풀이 0.5초 안에 쓴 연결을 검사 없이 내준 경우로 추정했지만, 로그만으로는 확정할 수 없었습니다.

![회차 B - 기존 DB의 세션을 하나씩 끊는 사이 연결 풀이 끊긴 연결 2개를 요청에 내줘 HTTP 500 두 건이 발생한 구조](images/projects/deploy-pipeline/evidence/rehearsal-b-failure.png)

**회차 C** · 요청 1,905건 중 61건이 실패했고 18건은 시작되지 않았습니다. 실패 대부분인 57건은 DB 설정 변경과 재시작 동안 새 연결을 기다리다 k6의 대기 시간(5초·2초)을 넘긴 요청입니다. 더 큰 문제는 **실패로 응답한 쓰기 18건이 모두 DB에 저장된 것**입니다. 그중 16건은 k6가 기다리기를 멈춘 뒤에 처리가 시작됐습니다. 프론트엔드의 요청 대기 시간도 5초여서, 사용자가 실패를 보고 다시 누르면 같은 폴더가 두 번 생길 수 있었습니다. 시작되지 않은 18건은 k6 설정에서 한 시나리오에 가상 사용자를 1명만 둔 탓이었습니다.

![회차 C - DB2가 재시작하는 동안 k6는 5초 뒤 포기했지만 백엔드는 연결을 기다렸다가 폴더를 저장한 시간표](images/projects/deploy-pipeline/evidence/rehearsal-c-failure.png)"""
solution = """널리 쓰이는 멱등성 키 방식과 Kubernetes의 Pod 정상 종료 절차를 기준으로 다섯 가지를 고쳐, 12월 5일 운영에 배포했습니다.

- **멱등성 키** · 폴더 만들기 요청에 `Idempotency-Key`를 붙였습니다. 업로드·이동 같은 다른 쓰기에는 아직 적용하지 않았습니다. 서버는 키별 처리 결과를 별도 표에 저장하고, 같은 키로 다시 오면 처음 응답을 그대로 돌려줍니다.
- **요청 기한 전달** · 프론트엔드가 남은 대기 시간을 `X-Request-Timeout-Ms`로 보내고, 서버는 요청을 처리하기 시작할 때 기한이 이미 지났으면 처리하지 않고 503으로 답합니다. 앱의 DB 연결 대기 상한은 30초에서 1.5초로 줄였습니다.
- **1회 재시도와 503** · 로그인 확인 단계의 사용자 조회가 일시적인 연결 오류(SQLState 08)를 만나면 남은 기한 안에서 한 번만 다시 시도합니다. 일시적인 DB 장애나 기한 초과는 HTTP 503과 `Retry-After`로 응답합니다.
- **정상 종료** · 앱이 진행 중인 요청을 마치고 내려가도록 `server.shutdown: graceful`을 설정했습니다. 리허설 매니페스트에도 운영과 같은 `preStop` 대기 20초를 넣었습니다.
- **k6 설정** · 시나리오마다 가상 사용자 수를 요청 빈도와 대기 시간에 맞춰 계산했습니다."""
result = """12월 5일 같은 키 재전송 시험에서 첫 요청과 재전송이 모두 HTTP 200과 같은 폴더를 반환했고, 재전송 응답에는 `Idempotent-Replayed: true`가 붙었습니다. 같은 키에 다른 이름을 보내면 422, 키를 비우면 400이었습니다.

같은 날 운영 전환에서 k6 요청 362건이 모두 HTTP 200이었고, 쓰기 응답 121건은 새 DB의 행과 일치했습니다. 기존 DB의 앱 계정을 잠근 뒤 1.592초에 연결 주소를 새 DB로 바꿨고, 이 구간에 시작한 쓰기는 0건입니다. 회차 C의 DB 재시작 조건은 아직 다시 시험하지 않았습니다. [운영 전환 녹화와 검증](#db-cutover)"""
architecture_image = "images/projects/deploy-pipeline/evidence/rehearsal-errors.png"
architecture_alt = "12월 5일 리허설 B - 폴더 생성과 DB 경로 조회가 반환한 HTTP 500 두 건"
architecture_label = "12월 5일 · 리허설 B의 HTTP 500 두 건"
architecture_marks = "12.3,34,87.6,64"
recording = { file = "cutover-rehearsal", caption = "12월 5일 · 리허설 B - 약 45초부터 오른쪽 위에 두 오류가 표시됩니다." }
evidence = [
  { label = "DB 전환 대비 코드 dev 반영 PR #45", url = "https://github.com/Lumisia/FileinNOut/pull/45" },
  { label = "DB 전환·재시작 안정화 운영 반영 PR #46", url = "https://github.com/Lumisia/FileinNOut/pull/46" },
]

[[troubleshooting]]
anchor = "db-bootstrap-cleanup"
title = "DB를 옮긴 뒤에도 옛 DB로 향하던 배포 초기화 작업을 껐습니다"
kind = "File in & Out · 운영 DB 전환 후"
architecture_image = "images/projects/deploy-pipeline/evidence/oci-bootstrap-disabled.png"
architecture_alt = "OCI 운영용 Helm 설정에서 mariadb.bootstrap.enabled 값을 false로 지정한 코드"
architecture_label = "OCI 운영에서 DB 초기화 작업을 끈 Helm 설정"
architecture_marks = "6,90.6,25,9"
cause = "앱을 공용 DB에 연결한 뒤에도 Helm의 초기화 작업은 배포 때마다 옛 DB에 연결했습니다. 전환 직후 배포의 바이너리 로그에서 초기화 SQL 다섯 개가 실행된 것을 확인했습니다. 작업을 그대로 두면 정리했던 File in & Out 스키마들이 다음 배포에서 다시 생길 수 있는 문제가 있었습니다."
solution = "전환 결과가 정상이면 옛 DB의 File in & Out 복사본을 정리하기로 결정했습니다. 공용 DB의 동작을 확인해 복사본을 정리한 뒤, OCI 운영용 Helm 설정에서 초기화 작업을 껐습니다. 한갓제주는 기존 DB에서 계속 운영했습니다."
result = "차트 테스트 17개가 통과했습니다. 수정 후 운영 배포에서 옛 DB에 새 바이너리 로그 이벤트는 없었고, 공용 DB의 File in & Out 테이블 25개와 새 앱 연결 10개를 확인했습니다."
evidence = [
  { label = "옛 DB 초기화 작업 비활성화 PR #47", url = "https://github.com/Lumisia/FileinNOut/pull/47" },
  { label = "OCI 운영 반영 PR #48", url = "https://github.com/Lumisia/FileinNOut/pull/48" },
]

[[troubleshooting]]
anchor = "origin-ip-disclosure"
title = "실수로 공개했던 IP를 교체하고 새 도메인으로 옮겼습니다"
kind = "후속 작업 · File in & Out·Callog · 도메인 전환 · 12월 11~12일"
cause_label = "문제 원인"
cause = """DB 전환을 관측하는 k6 스크립트가 Cloudflare를 거치지 않고 운영 원본에 연결하도록 `hosts` 설정에 OCI 공인 IP를 적었습니다. 11월 25일 이 코드가 공개 PR로 병합됐고, PR 본문의 `curl --resolve` 검증 명령에도 같은 주소가 들어갔습니다. 현재 코드에서 주소를 지운 뒤에도 공개된 과거 커밋과 PR 본문에 옛 주소가 남았습니다.

- [IP가 공개됐던 임시 DB 식별 API 추가 PR #32](https://github.com/Lumisia/FileinNOut/pull/32/changes)"""
investigation_label = "전환 목표"
investigation = "도메인을 `fileinnout.com`에서 `lumisia.dev`로 옮기는 김에, 이미 공개된 고정 IP도 새 OCI 예약 IP로 교체하기로 했습니다. 웹 접속을 새 주소로 연결하려면 DNS 외에도 Jenkins 접속 경로와 두 앱의 API·로그인·R2 설정을 함께 바꿔야 했습니다."
solution = """먼저 k6 스크립트에서 원본 주소를 제거하고, 실행할 때만 `ORIGIN_IP` 환경 변수로 받게 했습니다. 운영 전용 스크립트와 런북은 로컬 작업 폴더로 옮겼고, 공개 저장소 다섯 곳에 Git 훅을 설치해 커밋·푸시 전에 주소와 키의 노출을 검사하도록 했습니다.

1. **OCI 고정 IP와 Cloudflare DNS를 교체했습니다.** 기존 인스턴스에 새 예약 공인 IP를 연결하고, 새 영역의 웹용 A 레코드가 그 주소를 가리키게 했습니다. `fileinnout.lumisia.dev`, `callog.lumisia.dev`, `api.lumisia.dev`와 Swagger·모니터링 호스트를 새 영역에 구성했습니다. Jenkins용 Tunnel과 메일용 레코드는 각 서비스에 맞게 별도로 설정했습니다.

   ![1. Cloudflare의 lumisia.dev DNS 목록에 등록된 웹용 A 레코드와 Tunnel·메일 관련 레코드](images/projects/deploy-pipeline/evidence/domain-cutover-dns.png)

2. **Jenkins 접속 경로를 새 도메인으로 옮겼습니다.** Cloudflare Tunnel에 새 호스트에서 OCI 내부 Jenkins로 연결하는 규칙을 추가했습니다. 일치하는 규칙이 없는 요청은 마지막 규칙에서 `404`로 응답하게 했습니다. Jenkins 화면의 Google 로그인과 GitHub 웹훅 요청은 Cloudflare Access에서 경로별로 구성했습니다.

   ![2. cloudflared 설정에서 새 호스트를 OCI 내부 Jenkins에 연결하고 마지막 규칙에 404를 지정](images/projects/deploy-pipeline/evidence/domain-cutover-tunnel.png)

3. **Tunnel 설정을 검증한 뒤 적용했습니다.** OCI의 `/etc/cloudflared/config.yml` 규칙이 구문 검증을 통과한 뒤 `cloudflared`를 재시작했습니다. 재시작 결과가 `active`인 것을 확인했습니다.

   ![3. OCI 터미널에서 Tunnel 규칙 검증 OK와 재시작 후 active 상태를 확인](images/projects/deploy-pipeline/evidence/domain-cutover-tunnel-restart.png)

4. **두 앱의 API와 브라우저 설정을 새 주소에 맞췄습니다.** `api.lumisia.dev` 하나를 쓰면서 Ingress가 `/fileinnout/api`와 `/callog/api`를 각 앱으로 전달하도록 분리했습니다. 두 프런트의 API 주소는 배포 시 생성하는 설정 파일에서 읽게 했고, 백엔드의 허용 Origin과 로그인 쿠키 경로도 새 주소에 맞췄습니다. Jenkins가 새 라우팅용 Helm 값을 마지막에 읽게 해 이전 운영 설정이 새 주소를 덮어쓰는 문제를 막았습니다. 운영 R2 버킷에는 새 프런트 Origin을 반영했고, File in & Out의 네이버 로그인 콜백도 새 API 주소로 갱신했습니다.

   ![4. File in & Out R2 버킷의 CORS 정책에 새 프런트 Origin과 GET·PUT·HEAD를 설정](images/projects/deploy-pipeline/evidence/domain-cutover-r2-cors.png)"""
result_label = "운영 검증 결과"
result = """**새 도메인에서 프런트 2곳과 API 2곳이 HTTP 200을 반환했습니다.** 각 프런트의 JavaScript와 Swagger 화면이 로드됐고, 두 API의 OpenAPI 문서에서 각각 109개·119개 경로를 확인했습니다.

- **배포 확인** · 두 PR을 `main`에 병합한 뒤 운영 Pod의 이미지 태그를 병합 커밋과 대조했습니다. Callog는 첫 Jenkins 실행에서 이미지 빌드·푸시까지만 끝나 새 주소가 `404`였습니다. `DEPLOY_TO_K3S`를 켜서 운영 배포를 실행한 뒤 새 이미지와 `200` 응답을 확인했습니다.
- **파일·로그인 경로 확인** · R2 버킷 3곳이 새 프런트에서 보낸 `PUT` 사전 요청에 `204`와 해당 Origin을 반환했습니다. 네이버 로그인 시작 응답에는 새 콜백 주소가 들어 있었습니다. 이 검사에서 확인한 범위는 CORS 사전 요청과 로그인 시작 응답까지입니다."""
evidence = [
  { label = "File in & Out 도메인·API 경로 전환 PR #54", url = "https://github.com/Lumisia/FileinNOut/pull/54" },
  { label = "Callog 도메인·API 경로 전환 PR #14", url = "https://github.com/Lumisia/Callog/pull/14" },
]
+++

## 기대 효과

1. **OCI의 자원을 절약할 수 있다고 생각했습니다.**

   OCI 노드에서 MinIO가 사용하던 자원을 앱에 돌려줄 수 있다고 봤습니다. 파일을 R2로 옮긴 뒤 기존 MinIO와 전환에 사용한 대조용 파드를 정리했습니다.

   <p class="effect-result"><strong>결과)</strong> 노드의 CPU 요청 비율은 89% → 85%, 메모리 요청 비율은 39% → 37%로 줄었습니다.</p>

2. **File in & Out에 종속되던 DB와 파일 저장소를 앱과 분리해 따로 관리할 수 있습니다.**

   File in & Out의 데이터를 기존 앱 네임스페이스에서 별도 <code>data</code> 네임스페이스의 공용 DB로 옮겼습니다. MinIO가 맡던 File in &amp; Out과 한갓제주의 파일은 Cloudflare R2의 서비스별 버킷으로 이전했습니다. Callog도 같은 공용 DB를 사용합니다.

   <p class="effect-result"><strong>결과)</strong> File in &amp; Out의 앱과 공용 DB를 별도의 Helm 릴리스로 운영하고, 파일은 서비스별 R2 버킷에서 관리합니다.</p>

3. **MinIO 대신 Cloudflare의 R2를 사용하면 업로드와 다운로드 속도가 더 빨라질 것으로 예상했습니다.**

   File in & Out은 브라우저가 OCI API에서 서명 URL을 받은 뒤 R2에 직접 연결합니다. 기존에는 파일 본문이 Cloudflare를 거쳐 OCI의 MinIO까지 가야 했습니다. 전송 경로가 짧아지면 업로드와 다운로드 시간이 줄 것으로 예상했습니다.

   <p class="effect-result"><strong>결과)</strong> File in &amp; Out의 1 MiB 파일 본문 전송 p50은 올리기 3,907 → 447 ms, 내려받기 2,590 → 236 ms로 줄었습니다. 다만 <a href="#hangat-image-latency">한갓제주의 경우 오히려 늘어났습니다</a>.</p>

## 세 서비스를 어떻게 옮겼나

<div class="implementation-card migration-card">

<table class="project-comparison">
<thead><tr><th scope="col">서비스</th><th scope="col">저장소 전환</th><th scope="col">DB 전환</th><th scope="col">검증 결과</th></tr></thead>
<tbody>
<tr>
<th scope="row">File in &amp; Out</th>
<td data-label="저장소 전환"><div><p>기존 앱이 요청을 처리하는 동안 새 버전을 준비해, 롤링 배포로 파일 저장소를 MinIO에서 R2로 전환했습니다.</p><p>전환 뒤에는 브라우저가 서명 URL로 R2에 직접 파일을 올리고 받습니다.</p></div></td>
<td data-label="DB 전환"><div>새 DB가 기존 DB의 변경을 실시간으로 따라오게 한 뒤, 기존 DB의 앱 계정을 잠그고 1.592초 만에 연결 주소를 공용 DB로 바꿨습니다.</div></td>
<td data-label="검증 결과"><div><p>저장소 전환 중 k6 작업 14,760건이 모두 성공했습니다. 이 중 1,980건은 시험에서 올린 파일을 다시 내려받아 해시를 대조한 작업입니다.</p><p>운영 DB 전환의 쓰기 응답 121건도 새 DB에서 확인했습니다.</p></div></td>
</tr>
<tr>
<th scope="row">Callog</th>
<td data-label="저장소 전환"><div>롤링 배포로 프로필 사진 저장소를 R2에 연결했습니다. 브라우저가 서명 URL로 R2에 직접 사진을 올리고 읽습니다.</div></td>
<td data-label="DB 전환"><div>데모 서비스 형태였고 실사용자 데이터도 없었기 때문에, 앱을 잠시 멈추고 전용 DB의 덤프를 공용 DB에 복원한 뒤 연결 주소를 바꿨습니다.</div></td>
<td data-label="검증 결과"><div>R2 사진 조회 응답은 HTTP 200이었고, DB 테이블 57개의 대조 차이는 0이었습니다.</div></td>
</tr>
<tr>
<th scope="row">한갓제주</th>
<td data-label="저장소 전환">MinIO의 프로필 사진을 R2로 옮기고, OCI 백엔드가 새 버킷에서 사진을 읽도록 롤링 배포했습니다.</td>
<td data-label="DB 전환"><div>기존 DB 연결을 유지했습니다.<p class="comparison-reason"><span aria-hidden="true">↳</span> 개인적인 이유 때문에 잠시 DB 전환을 멈췄습니다.</p></div></td>
<td data-label="검증 결과">기존 사진 읽기 6,749건과 사진 변경 338건이 성공했습니다. 변경 직후 읽기 338건 중 4건은 503이었습니다. <a href="#hangat-photo-troubleshooting">→ 원인과 해결(트러블슈팅) 보기</a></td>
</tr>
</tbody>
</table>

</div>

<nav class="migration-section-links" aria-label="마이그레이션 문서 내 이동">
  <a href="#k6-performance">p50·p95·p99 그래프</a>
  <a href="#troubleshooting">트러블슈팅 네 건</a>
  <a href="#setup">설정 과정과 원본 화면</a>
</nav>

## 전환 전후 k6 성능 비교 {#k6-performance}

**File in & Out의 파일 본문 전송 시간(p50)은 B0보다 B2에서 1 MiB 내려받기 약 90%, 올리기 약 88%, 10 MiB 내려받기 약 77%, 올리기 약 74% 줄었고, 한갓제주의 서버 경유 사진 조회는 느려졌습니다.** 그래프는 전환 전(B0), R2 전환 후(B1), DB 이전 후(B2)를 비교합니다. B2는 12월 7일에 측정했습니다. 한갓제주는 저장소 전환 전후인 B0와 B1을 표시했습니다.

각 단계에서 5분씩 세 번 실행했고, 준비 구간을 빼고 성공한 요청만 집계했습니다. 삭제는 휴지통 이동과 영구 삭제 두 요청의 시간을 더한 값입니다. 그래프의 막대는 회차별 p50·p95·p99를 구한 뒤 각각 가운데 값을 택한 것입니다. p95가 100 ms라면 해당 회차의 요청 중 95%가 약 100 ms 안에 끝났다는 뜻입니다.

### File in & Out · 1 MiB

{{< evidence "images/projects/deploy-pipeline/evidence/k6-fileinnout-p50.png" "File in & Out · 1 MiB · 작업별 p50 응답 시간(ms) · 화살표 위 숫자: B0 → B2 변화" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/k6-fileinnout-p95.png" "File in & Out · 1 MiB · 작업별 p95 응답 시간(ms) · 화살표 위 숫자: B0 → B2 변화" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/k6-fileinnout-p99.png" "File in & Out · 1 MiB · 작업별 p99 응답 시간(ms) · 화살표 위 숫자: B0 → B2 변화" >}}

<details><summary>작업별 p50 / p95 / p99 수치 보기 (ms)</summary>

| 작업 | B0 개편 전 | B1 R2 전환 후 | B2 DB 이전 후 |
| --- | --- | --- | --- |
| 파일 목록 | 10.20 / 14.01 / 17.05 | 9.97 / 14.64 / 19.09 | 33.74 / 41.32 / 46.58 |
| 용량 요약 | 13.16 / 17.32 / 20.44 | 13.21 / 19.48 / 24.20 | 15.43 / 24.19 / 28.28 |
| 다운로드 링크 | 10.32 / 12.50 / 15.59 | 10.38 / 15.24 / 18.32 | 9.53 / 13.56 / 16.05 |
| 파일 내려받기 | 2,590.23 / 9,138.39 / 9,467.88 | 236.28 / 515.05 / 650.00 | 256.29 / 542.76 / 563.46 |
| 업로드 시작 | 14.57 / 19.03 / 21.86 | 269.24 / 303.10 / 378.93 | 283.19 / 323.77 / 362.82 |
| 파일 올리기 | 3,907.14 / 6,576.83 / 9,290.40 | 446.95 / 854.26 / 1,432.26 | 464.71 / 899.36 / 1,331.76 |
| 업로드 완료 | 24.72 / 31.74 / 32.67 | 849.57 / 950.96 / 1,064.97 | 910.35 / 1,026.19 / 1,084.08 |
| 삭제 | 32.79 / 38.97 / 41.53 | 212.57 / 240.34 / 280.02 | 239.39 / 283.45 / 303.70 |
</details>

#### File in & Out의 파일 목록 p95는 14.64 → 41.32 ms로 늘었습니다. {#file-list-latency .performance-subhead}

**늘어난 이유는 두 가지가 겹쳤기 때문입니다.**

1. **목록 API가 전체를 한 번에 돌려줍니다.** 시험에 쓴 `GET /file/list`는 페이지나 폴더 단위로 나누지 않고, 사용자의 파일과 폴더 전체를 한 번에 반환합니다. 목록이 커질수록 DB에서 읽고 JSON으로 만들어 보내는 양도 함께 늘어납니다. 나눠서 받는 `/file/list/page`도 있지만 이 시험에서는 쓰지 않았습니다.
2. **처음에는 비어 있던 목록이 나중에 커졌습니다.** B1 대표 응답은 빈 목록(2 B)이었고, B2 때는 리허설과 운영 전환에서 만든 폴더 537개가 남아 있었습니다. B2 응답 크기의 중앙값은 약 251 kB였습니다.

B1과 B2는 서로 다른 날 같은 경로로 잰 벤치입니다. 그래서 이 차이에는 DB 교체만이 아니라 목록 크기의 변화가 함께 들어 있습니다. DB를 바꾼 순간만 비교한 값은 [운영 전환의 목록 응답](#cutover-list)에 따로 정리했습니다.

### File in & Out · 10 MiB

{{< evidence "images/projects/deploy-pipeline/evidence/k6-fileinnout-10mb-p50.png" "File in & Out · 10 MiB · 작업별 p50 응답 시간(ms) · 화살표 위 숫자: B0 → B2 변화" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/k6-fileinnout-10mb-p95.png" "File in & Out · 10 MiB · 작업별 p95 응답 시간(ms) · 화살표 위 숫자: B0 → B2 변화" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/k6-fileinnout-10mb-p99.png" "File in & Out · 10 MiB · 작업별 p99 응답 시간(ms) · 화살표 위 숫자: B0 → B2 변화" >}}

<details><summary>작업별 p50 / p95 / p99 수치 보기 (ms)</summary>

| 작업 | B0 개편 전 | B1 R2 전환 후 | B2 DB 이전 후 |
| --- | --- | --- | --- |
| 업로드 시작 | 13.58 / 15.53 / 21.96 | 264.09 / 302.38 / 351.28 | 276.65 / 338.95 / 374.80 |
| 파일 올리기 | 2,708.93 / 2,831.67 / 2,862.97 | 692.43 / 1,819.68 / 2,113.28 | 715.29 / 1,468.87 / 1,843.78 |
| 업로드 완료 | 24.41 / 28.94 / 29.82 | 831.38 / 929.40 / 1,020.65 | 908.26 / 1,013.72 / 1,065.22 |
| 다운로드 링크 | 9.25 / 10.79 / 14.50 | 10.21 / 14.10 / 17.09 | 10.01 / 13.64 / 17.03 |
| 파일 내려받기 | 2,178.09 / 2,379.91 / 2,756.15 | 433.90 / 968.14 / 2,832.46 | 507.65 / 920.39 / 1,338.77 |
| 삭제 | 32.05 / 38.93 / 40.94 | 204.92 / 235.95 / 264.93 | 234.26 / 271.87 / 322.37 |
</details>

#### 업로드 시작·완료와 삭제는 R2 전환 뒤 170\~810 ms 늘었습니다 {#server-storage-calls .performance-subhead}

**쉽게 말해, 세 작업은 백엔드가 저장소에 물어보고 답을 받은 뒤에야 응답합니다.** MinIO는 백엔드와 같은 노드에 있어 묻고 답하는 일이 노드 안에서 끝났습니다. R2는 OCI 밖에 있어서, 한 번 물을 때마다 약 0.2초가 더 걸린 것으로 추정했습니다. 업로드 완료는 네 번 묻기 때문에 가장 많이 늘었습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/upload-storage-calls.png" "작업별 저장소 호출 수와 10 MiB p50 변화 · 업로드 시작 1번(14 → 264 ms), 업로드 완료 4번(24 → 831 ms), 삭제 1번(32 → 205 ms), 저장소를 부르지 않는 다운로드 링크(9 → 10 ms)" >}}

호출 수는 B1 시점 코드에서 확인했습니다. 업로드 시작은 업로드를 만드는 호출 1번, 업로드 완료는 객체 확인 → 조각 목록 조회 → 조각 합치기 → 크기 확인 4번, 삭제는 객체 삭제 1번입니다. 늘어난 시간을 호출 수로 나누면 250 · 202 · 173 ms로 비슷합니다. 네트워크 왕복과 R2 처리 시간의 비중은 따로 재지 않았습니다.

- **대조군** · 같은 백엔드를 거치지만 저장소를 호출하지 않는 다운로드 링크는 9 → 10 ms로 거의 같았습니다. 그래서 늘어난 시간은 DB보다 저장소 호출 쪽에서 생긴 것으로 추정했습니다.
- **업로드 코드도 함께 바뀌었습니다** · B0는 11월 30일 업로드 세션 코드를 배포하기 전에 측정했습니다. 그전에는 브라우저가 조각을 임시 파일로 올리고 서버가 MinIO 안에서 합쳤습니다. 그래서 B0 → B1 차이에는 저장소와 업로드 코드의 변화가 함께 들어 있습니다.
- **같은 코드에서 저장소만 바꾼 비교** · 12월 1일 저장소 전환 시험은 같은 업로드 코드로 작은 파일을 올렸습니다. 시작·올리기·완료를 합친 p50이 MinIO 395 ms → R2 1,458 ms로 늘었습니다. 이 값에는 브라우저에서 저장소로 보내는 시간도 들어 있습니다.
- **세 단계 p50의 합은 줄었습니다** · 시작·올리기·완료의 p50을 더하면 2,747 → 1,788 ms입니다. 업로드 한 건 전체의 분포는 기록하지 않아, 이 값은 각 단계 가운데 값의 합입니다. 파일 본문 전송에서 줄어든 시간이 서버 호출로 늘어난 시간보다 컸습니다.
- **B2** · DB 이전 뒤 세 작업은 B1보다 13\~77 ms 더 걸렸습니다. 그사이 백엔드 버전도 바뀌어, 이 차이가 DB 이전, 코드, 측정 시간대 중 어디에서 왔는지 나누지 못했습니다.

#### File in & Out의 10 MiB 다운로드 p95는 2,380 → 968 → 920 ms로 줄었습니다 {#file-download-10mib .performance-subhead}

**가장 큰 폭으로 줄어든 시점은 DB를 그대로 두고 저장소를 바꾼 B1입니다.** 시험 PC에서 기존 MinIO 요청은 Cloudflare 로스앤젤레스 접점을 거쳐 춘천 OCI로 갔습니다. R2로 바꾼 뒤에는 서울 접점에서 파일을 받았습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/fileinnout-storage-paths.png" "File in & Out 파일 내려받기 경로 · 전환 전에는 Cloudflare 프록시(로스앤젤레스)를 거쳐 춘천 OCI의 MinIO까지 갔고, 전환 후에는 브라우저가 서명 URL로 R2(서울 접점)에서 바로 받습니다." >}}

**가장 느린 쪽(p99)은 회차마다 크게 흔들렸습니다.** B1·B2 한 회차의 다운로드는 94\~99건이어서 p99는 가장 느린 1\~2건으로 정해집니다. B1 세 회차의 p99는 4,754 · 2,832 · 1,058 ms, B2는 2,131 · 1,107 · 1,339 ms였고, 그래프에는 각 단계의 가운데 값인 2,832 ms와 1,339 ms를 표시했습니다. 같은 B2를 다음 날 다시 쟀을 때는 p99 가운데 값이 2,319 ms였습니다.

- **B1과 B2의 p99 차이는 DB 이전의 효과로 보지 않았습니다.** 파일 본문은 브라우저가 R2에서 직접 받아 DB를 거치지 않습니다. 가장 느린 1\~2건이 p99를 정하므로, 회차별 흔들림이 차이의 주된 원인으로 추정했습니다.
- **전환 전 첫 회차는 표본이 적었습니다.** 다운로드가 7건뿐이라 p95가 52.05초로 계산됐습니다.
- 이 시험에서는 저장소와 네트워크 경로가 함께 바뀌어 각각의 효과를 분리할 수 없습니다.

<details><summary>R2 전환 직후 10 MiB 측정 세 회의 k6 원본 집계 보기</summary>

아래 화면에서 파일 본문을 내려받은 행은 <code>dl_object</code>입니다. 각 회차의 p95는 968ms, 1,205ms, 700ms였습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/storage-run.png" "10 MiB 본 측정 세 회의 파일 본문 다운로드 행" "0.3,20,62,3.5|0.3,54.3,62,3.5|0.3,88.8,62,3.5" >}}

</details>

### 한갓제주

{{< evidence "images/projects/deploy-pipeline/evidence/k6-hangat-p50.png" "한갓제주 · 작업별 p50 응답 시간(ms) · 화살표 위 숫자: B0 → B1 변화" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/k6-hangat-p95.png" "한갓제주 · 작업별 p95 응답 시간(ms) · 화살표 위 숫자: B0 → B1 변화" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/k6-hangat-p99.png" "한갓제주 · 작업별 p99 응답 시간(ms) · 화살표 위 숫자: B0 → B1 변화" >}}

<details><summary>작업별 p50 / p95 / p99 수치 보기 (ms)</summary>

| 작업 | B0 개편 전 | B1 R2 전환 후 |
| --- | --- | --- |
| 한적한 장소 | 299.10 / 313.91 / 327.45 | 293.26 / 322.72 / 363.03 |
| 메인 코스 | 294.62 / 310.24 / 321.87 | 295.84 / 321.18 / 348.89 |
| 공개 프로필 사진 | 348.24 / 446.81 / 515.56 | 433.02 / 554.68 / 720.19 |
</details>

#### 한갓제주의 사진 조회 p95는 447 → 555 ms, p99는 516 → 720 ms로 늘었습니다. {#hangat-image-latency .performance-subhead}

**한갓제주는 사진을 읽는 요청이 OCI 백엔드를 거칩니다.** 저장소를 바꾸기 전에는 백엔드가 같은 노드의 MinIO를 읽었습니다. 전환 뒤에는 외부 R2에서 사진을 받아 브라우저에 전달합니다. p50도 348 → 433 ms로 85 ms 늘었습니다.

**p95·p99의 증가는 세 회차 모두 같은 방향이었습니다.** 회차당 사진 조회가 약 1,200건이라 p99도 느린 12건 안팎으로 정해져 File in & Out 다운로드보다 덜 흔들립니다. B1 세 회차의 p95(538 · 561 · 555 ms)와 p99(713 · 720 · 777 ms)는 B0의 어느 회차(p95 367\~464 ms, p99 513\~607 ms)보다도 높았습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/storage-request-paths.png" "File in & Out은 브라우저가 R2에서 바로 파일을 받습니다. 한갓제주는 OCI 백엔드가 R2에서 사진을 읽어 전달하는 방식이므로 나중에 고도화해서 클라우드플레어에서 바로 받을 수 있게끔 할 예정입니다." >}}
## 운영 DB 전환과 검증 {#db-cutover}

**12월 5일 운영 전환에서 k6 요청 362건이 모두 HTTP 200이었습니다.** 성공 응답만으로 실제 저장을 판단하기 어려워 쓰기 응답 121건의 ID를 새 DB와 대조했고, 중복이나 누락 없이 모두 일치했습니다. 시험은 같은 계정에서 목록을 초당 한 번 읽고 2초마다 폴더를 만들었습니다.

{{< migration-video "db-cutover" "12월 5일 · 운영 DB 전환 상황판과 k6 실시간 요청 · 40초부터 재생" "40" >}}

**기존 DB의 앱 계정을 잠근 뒤 1.592초에 연결 주소를 새 DB로 바꿨고, 2.175초에 새 DB의 첫 커밋을 관측했습니다.** 새 DB의 첫 앱 세션은 2.108초에 보였습니다. 잠금 → 남은 세션 종료 → 새 DB가 마지막 변경까지 따라왔는지 확인 → 구조와 체크섬 대조 → 복제 중지 → 새 DB 쓰기 허용 → 앱 연결 주소 변경 순서로 진행했습니다. 연결을 바꾸는 구간에 들어온 읽기 한 건은 1.363초 뒤 성공했습니다. 이 구간에 시작한 쓰기는 0건이었습니다. 영상의 약 1분 3초부터 계정 잠금과 새 DB의 쓰기 허용이 보입니다.

### 임시 API로 백엔드의 DB 연결을 확인했습니다 {#db-identity}

**임시 API를 이용해서 백엔드가 실제로 어느 DB에 연결됐는지 확인했습니다.** 임시 API(`GET /api/test/db-identity`)는 MariaDB의 서버 번호, 읽기 전용 상태, 응답한 파드 이름을 반환하는 형태로 했습니다. 함께 추가한 k6 스크립트는 응답을 받을 때마다 0.1초 쉬고 이 API를 다시 호출해 연결 대상과 실패 구간을 시간표로 남겼습니다.

**정상 응답과 실제 저장을 구분해서 확인했습니다.** 운영 전환의 쓰기 결과는 k6가 받은 응답의 ID와 새 DB의 행을 대조했고, 전환 시점은 앱 로그와 새 DB의 첫 커밋을 관측한 시각으로 확인했습니다. 검증을 마친 뒤 12월 6일 임시 API와 전용 폴링 스크립트를 제거했습니다.

- [임시 DB 식별 API 추가 PR #32](https://github.com/Lumisia/FileinNOut/pull/32)
- [임시 DB 식별 API 제거 PR #50](https://github.com/Lumisia/FileinNOut/pull/50)

### 전환 전후 파일 목록 응답을 비교했습니다 {#cutover-list}

{{< evidence "images/projects/deploy-pipeline/evidence/cutover-list-p95.png" "운영 전환 때 같은 계정의 목록 조회 p95. 기존 DB 54.25 ms, 새 DB 53.40 ms, 전환 60초 후부터 55.00 ms" >}}

**DB만 바뀐 앞뒤를 같은 회차 안에서 비교하면, 목록 p95는 기존 DB 54.25 ms, 새 DB 53.40 ms로 거의 같았습니다.** 12월 5일 운영 전환 회차에서 같은 계정의 목록을 초당 한 번 조회했고, 전환 5초 전부터 7초 뒤까지를 빼고 기존 DB 56건과 새 DB 173건을 비교했습니다. 전환 60초 뒤부터의 120건은 p95가 55.00 ms였습니다. 시험하는 동안 폴더는 416개에서 537개로 늘었습니다.

앞의 [파일 목록 p95 14.64 → 41.32 ms](#file-list-latency)와는 답하는 질문이 다릅니다.

| | 14.64 → 41.32 ms | 54.25 → 53.40 ms |
| --- | --- | --- |
| 비교한 것 | 서로 다른 날의 벤치 B1과 B2 | 한 운영 전환 회차 안의 DB 교체 직전과 직후 |
| 목록 크기 | 빈 목록 → 폴더 537개 | 416 → 537개, 같은 회차 안에서 조금씩 증가 |
| 요청 경로 | 원본 서버의 공개 API | 백엔드로 바로 연결한 포트 포워드 |
| 알 수 있는 것 | 목록이 커진 영향이 함께 들어간 변화 | DB 교체 자체의 영향 |

두 측정은 요청 경로와 요청 빈도가 달라, 54 ms와 41 ms처럼 서로 다른 표의 값끼리는 비교하지 않았습니다.

전환 전날의 복제 시험에서는 감시 스크립트가 두 DB를 각각 1,207번 조회했고, 업무 행 수는 두 DB 모두 302개로 같았습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/replica-counts.png" "12월 4일 · 복제 시험 감시 요약 - 두 DB 모두 조회 응답 1,207번, 업무 행 302개" "31,0.5,68.5,99" >}}

## 저장소 전환을 위한 코드 변경

- File in & Out · 큰 파일을 조각으로 나눠 R2에 올리도록 업로드 세션을 도입했습니다. 백엔드를 교체해도 같은 세션에서 업로드를 이어갈 수 있는지 시험했습니다.

  {{< github-commit "https://github.com/Lumisia/FileinNOut/commit/55b25c1d5189f3b087de7de3df99a957984aa279" "File in & Out 업로드 변경 커밋" >}}

- Callog · 파일 올리기와 조회에 사용하는 서명 URL이 R2를 가리키도록 S3 호환 클라이언트 설정을 변경했습니다.

  {{< github-commit "https://github.com/Lumisia/Callog/commit/9b21dc5d9d8de1f09823643025d95bd334d525d1" "Callog 저장소 연결 변경 커밋" >}}

- Callog · 롤링 배포 때 기존 파드와 새 파드가 함께 뜰 수 있도록 CPU 쿼터를 조정했습니다. R2 접속 키가 빠지면 배포 전에 확인하도록 점검도 추가했습니다.

  {{< github-commit "https://github.com/Lumisia/Callog/commit/092420045a2b575b0b575b6ede439d0fb4fda334" "롤링 배포 점검 변경 커밋" >}}

{{< project-troubleshooting >}}

## 실제 운영 환경을 설정한 과정 {#setup}

<div class="implementation-card migration-card">

<table class="project-comparison">
<caption>운영 환경 설정 단계와 검증</caption>
<thead><tr><th scope="col">단계</th><th scope="col">설정·전환</th><th scope="col">검증</th></tr></thead>
<tbody>
<tr><th scope="row"><a href="#setup-db">1단계 · 공용 DB 준비</a></th><td data-label="설정·전환">기존 DB를 백업하고 바이너리 로그를 켠 뒤, Terraform과 Helm으로 <code>data</code> 네임스페이스에 MariaDB와 영구 볼륨을 배포했습니다.</td><td data-label="검증">백업을 임시 DB에 복원해 행 수를 대조하고, MariaDB 파드가 실행되고 볼륨이 연결됐는지 확인했습니다.</td></tr>
<tr><th scope="row"><a href="#setup-r2">2단계 · R2 준비와 백업</a></th><td data-label="설정·전환">서비스별 버킷과 접근 키를 만들고 브라우저에서 허용할 출처와 메서드를 설정했습니다.</td><td data-label="검증">S3 호환 동작과 Sippy 동작을 시험하고, 시험 파일을 OCI에 버전별로 보관한 뒤 R2에 다시 복원했습니다.</td></tr>
<tr><th scope="row"><a href="#setup-hangat">3단계 · 한갓제주 파일 이전</a></th><td data-label="설정·전환">사진을 사전 복사하고 OCI 백엔드와 사진 정리 배치의 저장소를 R2로 전환했습니다.</td><td data-label="검증">사전 대조 16개와 최종 실사용 객체 14개가 일치했습니다. 변경 직후 조회는 334/338건이 성공했습니다.</td></tr>
<tr><th scope="row"><a href="#setup-services">4단계 · File in &amp; Out과 Callog 전환</a></th><td data-label="설정·전환">File in &amp; Out은 운영 중에 파일 저장소를 R2로 전환하고, 실시간 복제를 거쳐 공용 DB로 옮겼습니다. Callog는 R2에 연결하고, DB는 앱을 잠시 멈추고 옮겼습니다.</td><td data-label="검증">File in &amp; Out은 k6 작업 14,760건 실패 0과 운영 DB 쓰기 121건 대조, Callog는 테이블 57개 대조로 확인했습니다.</td></tr>
<tr><th scope="row"><a href="#setup-cleanup">5단계 · 자원 정리와 백업 복원</a></th><td data-label="설정·전환">기존 MinIO를 철거하고 파일·DB 백업을 독립적으로 운영했습니다.</td><td data-label="검증">철거 뒤 업로드, 노드 요청 비율과 정기 파일 백업을 확인하고, DB 덤프를 임시 DB에 복원했습니다.</td></tr>
</tbody>
</table>

</div>

<div class="implementation-card migration-card">

### 1단계 · 공용 DB를 앱과 별도로 배포 {#setup-db}

**앱을 다시 배포할 때 DB의 수명에 영향을 주지 않도록 공용 MariaDB를 따로 배포했습니다.** 기존 DB의 덤프와 체크섬을 보관하고 바이너리 로그를 켰습니다. 변경 사항을 행 단위로 기록해 새 DB에서 이어서 복제할 수 있게 했습니다.

#### 백업 복원 시험 · 22.9초, 복원 전후 행 수 일치

11월 25일 초기 전체 덤프를 임시 MariaDB에 복원했습니다. 복원에 22.9초가 걸렸고, 복원 전후의 행 수 집계가 일치했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/restore-test-rowcount.png" "11월 25일 · 초기 전체 덤프를 임시 MariaDB에 복원 - 22.9초, 복원 전후 행 수 일치" "0.2,21.3,15.2,7.5|0.2,70.8,15.8,8.2" >}}

#### 바이너리 로그 적용 재시작 · 29.6초 중단

**기존 DB에 바이너리 로그를 켜려면 재시작이 필요했습니다.** 서비스에 주는 영향을 숫자로 남기려고 k6가 [임시 DB 식별 API](#db-identity)를 응답을 받을 때마다 0.1초 쉬고 다시 호출하게 했습니다. 11월 29일 재시작에서 요청이 다시 성공하기까지 29.6초가 걸렸습니다. DB 준비에 약 23초, 백엔드 재연결에 약 7초였습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/binlog-restart-downtime.png" "11월 29일 · 바이너리 로그 적용 재시작 - DB 식별 API 호출이 HTTP 500 또는 시간 초과로 실패한 구간" "0.3,7.7,27.6,69.3" >}}

#### Terraform으로 공용 DB 배포 · 삭제 보호와 600초 준비 대기

11월 29일에 만든 Terraform의 `terraform/data.tf`는 `charts/data`를 `data` 네임스페이스에 배포합니다. Helm이 준비 상태를 확인하도록 최대 600초를 주고 삭제 보호를 적용했습니다. 배포 후 MariaDB 파드가 실행되고 영구 볼륨이 연결됐는지 확인했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/data-helm-release.png" "Terraform에서 Helm 배포의 대기·시간 제한과 삭제 보호를 지정한 부분" "4,45,90,15|4,61.4,93.7,13.7" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/data-pvc.png" "공용 네임스페이스에서 MariaDB 파드가 Running이고 볼륨이 Bound인 상태" "0.2,24,28,16|0.2,66,28,16" >}}

<details><summary>Terraform 적용 중 만난 오류 두 건</summary>

- **OCI 인증 설정을 찾지 못함** · 제공자가 기본 위치의 OCI 설정 파일을 찾다가 실패했습니다. 설정 파일을 저장소 밖에 따로 보관하고 `providers.tf`가 그 파일을 읽도록 바꿨습니다.

  {{< evidence "images/projects/deploy-pipeline/evidence/terraform-config-error.png" "11월 29일 · terraform plan - 기본 위치의 OCI 설정 파일이 없어 실패" "2.4,36.1,96.8,9.9" >}}

- **Kubernetes API 연결 거부** · PC와 서버 사이의 Kubernetes API(6443) 터널을 닫은 상태에서 plan을 실행해 `data` 네임스페이스 조회가 거부됐습니다. 터널을 다시 연 뒤 plan이 성공했습니다.

  {{< evidence "images/projects/deploy-pipeline/evidence/terraform-tunnel-error.png" "11월 29일 · terraform plan - 6443 포트 터널이 닫혀 클러스터 연결 거부" "1.3,40.8,98.5,7.5|2.6,87.7,97,7.2" >}}

</details>

#### 초기 DB 백업, 바이너리 로그와 차트 설정 화면 5장

{{< evidence "images/projects/deploy-pipeline/evidence/db-inventory.png" "초기 전체 DB 덤프·검사 파일과 사용자 정의를 따로 보관한 목록" "0.3,0.5,98,96" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/mariadb-template.png" "Helm 컨테이너 템플릿에서 MariaDB 추가 인수를 넘기는 부분" "11,50,87,30" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/mariadb-binlog.png" "기존 DB의 서버 번호, 바이너리 로그 형식과 보존 기간" "1,24,98,33" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/terraform-providers.png" "Terraform에서 OCI·Helm·Kubernetes 제공자의 버전 범위를 고정한 설정" "1,21,91,70" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/shared-chart.png" "공용 data 차트의 이름·종류·버전" "2,28,95,45" >}}

</div>

<div class="implementation-card migration-card">

### 2단계 · R2 버킷과 백업 구성 {#setup-r2}

**운영용 R2 버킷 네 개에 접근 권한을 나눴습니다.** 운영 파일을 넣기 전에 별도의 시험 버킷에서 어떤 웹사이트가 GET과 PUT을 보낼 수 있는지 먼저 확인했습니다. 브라우저의 요청 허용 설정인 CORS도 이때 검증했습니다. 운영 버킷은 File in & Out 개인·워크스페이스, 한갓제주 사진, Callog 사진에 각각 할당했습니다.

정기 작업이 매일 R2에서 OCI Object Storage로 복사하도록 설정했습니다. OCI의 버전 관리를 사용해 시험 파일의 서로 다른 두 버전을 보관했습니다. 이전 버전(v1)을 꺼내 내용을 확인했고, v2를 꺼내 R2의 원래 자리에 다시 썼습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/r2-compatibility.png" "시험 버킷에서 S3 호환 동작을 시험한 결과 PASS 15, FAIL 0, INFO 2" "0.3,92.7,49,6.2" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/restore-object.png" "OCI 백업에서 v2를 꺼내 SHA-256을 대조하고 R2에 다시 쓴 터미널과 R2의 10바이트 파일" "0.2,48.3,56.4,11.2|59.6,63.6,29.5,7.1" >}}

#### Sippy 사전 시험 · PASS 5, FAIL 0

**Sippy는 R2에 없는 파일을 처음 읽을 때 기존 저장소에서 가져와 R2에 복사하는 기능입니다.** 운영에 쓰기 전에 시험 버킷에서 다섯 가지 동작을 확인했습니다. R2에 없는 객체를 S3 API와 서명 URL로 읽으면 MinIO에서 가져왔고, 읽은 객체만 R2에 복사됐습니다. 반대로 R2에서 지운 객체를 다시 읽으면 MinIO에서 되살아날 수 있다는 점은 별도 항목(INFO)으로 기록했습니다. 그래서 전환이 끝나면 Sippy를 바로 끄는 순서를 계획에 넣었습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/sippy-precheck.png" "11월 29일 · Sippy 사전 시험 - PASS 5, FAIL 0, 지운 객체가 되살아나는 동작은 INFO로 기록" "0.4,59,76.6,9.5|0.4,75.2,29.6,10.4" >}}

#### 버킷 생성, CORS, 다섯 연결과 백업 버전 확인 화면

{{< evidence "images/projects/deploy-pipeline/evidence/r2-create.png" "시험 버킷 생성 전 R2 콘솔에서 지정한 이름과 위치 설정" "26.8,4.5,38.7,75.6" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/file-cors.png" "File in & Out R2 버킷에서 웹 Origin과 브라우저 요청 메서드를 허용한 정책" "7,18,92,24" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/r2-access.png" "운영 버킷 네 개와 시험 버킷 한 개의 접근 결과" "0.5,33,57,55" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/backup-versions.png" "같은 시험 파일을 두 번 백업해 OCI에 서로 다른 버전이 쌓인 목록" "0.5,74,99,22" >}}

</div>

<div class="implementation-card migration-card">

### 3단계 · 한갓제주 사진 이전 {#setup-hangat}

**한갓제주는 DB와 공개 이미지 주소를 유지한 채, OCI 백엔드와 사진 정리 배치가 사용하는 저장소를 MinIO에서 R2로 바꿨습니다.** 운영 중 사진을 바꾼 직후에도 읽을 수 있는지 확인하기 위해 기존 사진 조회, 사진 변경, 변경 직후 조회를 따로 기록했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/hangat-storage-switch.png" "한갓제주의 공개 이미지 주소와 MariaDB 연결은 유지하고, OCI 백엔드와 사진 정리 배치의 저장소를 MinIO에서 Cloudflare R2로 변경한 구성" >}}

#### 사진 사전 복사 · 객체 16개의 SHA-256 일치

기존 MinIO에 연결한 상태로 116초간 리허설했습니다. 이미지 조회 **465건**, 사진 변경 **24건**, 변경 직후 조회 **24건**이 모두 성공했습니다. 이어 기존 객체 **16개(5.24 MiB)**를 R2에 먼저 복사했습니다. 두 저장소에서 객체 키, 크기, SHA-256을 대조해 16개가 모두 일치하는 것을 확인했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/object-checksums.png" "한갓제주 사전 복사 후 양쪽 저장소에서 객체 16개의 키·크기·SHA-256을 대조한 결과" "0.4,27,41,69" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/hangat-r2-object.png" "11월 30일 · R2 콘솔 - 사전 복사된 한갓제주 프로필 사진 객체(116.01 kB)" "25.6,1.3,41.7,3.3|27,20.2,64.9,5" >}}

#### 롤링 배포 전환 · 변경 직후 조회 334/338건 성공

미리 옮긴 파일을 대조한 뒤 MinIO에서 생기는 추가 업로드와 삭제를 R2에 반영하도록 감시를 켰습니다. 복사 도구의 첫 전체 비교는 R2가 MinIO 전용 목록 옵션을 지원하지 않아 실패했습니다. 그래서 직전에 별도 도구로 대조한 결과를 기준으로 삼았습니다. 이어진 변경 감시에서는 **복사 44건과 삭제 44건**이 반영됐습니다. 사진이 R2에 도착하기까지는 **1.59\~1.76초**가 걸렸습니다. 그 사이에 R2에서 사진을 읽으면 기존 MinIO에서 가져올 수 있도록 Sippy를 켰습니다.

11월 30일 백엔드와 사진 정리 배치의 저장소 설정을 R2로 바꿨습니다. 새 백엔드가 준비된 시점부터 기존 파드가 종료되기 시작할 때까지 **19.7초** 동안 두 버전이 함께 응답했습니다. 기존 사진 읽기 **6,749건**과 사진 변경 **338건**은 모두 성공했습니다. 변경 직후 조회는 **334/338건** 성공했고, 나머지 **4건**은 두 버전이 함께 응답한 구간에서 HTTP 503을 받았습니다. [사진 조회 실패와 원인](#hangat-photo-troubleshooting)

{{< evidence "images/projects/deploy-pipeline/evidence/hangat-cutover-timeline.png" "원본 k6·파드 로그의 전환 확대 화면. 파란색은 MinIO, 주황색은 R2로 파드 시점을 기준으로 추정했습니다. 빨간 X 네 개는 실제 503 응답입니다." >}}

<span id="hangat-sippy-retest"></span>캐시 우회 규칙을 넣은 뒤 같은 시험 문자열을 다섯 확장자로 다시 읽었고, 모두 첫 조회에 성공했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/sippy-file-types.png" "11월 30일 · 캐시 우회 뒤 재시험 - 다섯 확장자에서 같은 시험 문자열을 읽은 결과" "0,28,23.3,22" >}}

#### 전환 확인과 되돌리기 경로 · 실사용 객체 14개 일치

{{< evidence "images/projects/deploy-pipeline/evidence/hangat-verification-rollback.png" "공개 이미지 API 응답과 R2 객체의 SHA-256을 대조하고, 정방향 복사와 Sippy 종료 뒤 R2에서 MinIO로 5분마다 역방향 복사를 구성한 과정" >}}

전환 전부터 추적한 사진은 R2 객체와 공개 API 응답의 SHA-256이 일치했습니다. 전환 뒤 새로 바꾼 시험 사진이 **R2에만 있는 것**도 역방향 복사를 켜기 전에 확인했습니다. 최종 대조에서는 실사용 객체 **14개**의 크기와 SHA-256이 일치했습니다. 차이가 난 세 객체는 모두 시험 사진이었습니다. 누락처럼 보인 사진 한 장은 이미 복사된 뒤 앱에서 삭제한 것이어서, 그 사진을 되살릴 수 있는 일괄 재복사는 건너뛰었습니다.

삭제한 사진이 옛 저장소에서 다시 불려오지 않도록 Sippy를 종료했습니다. MinIO → R2 복사를 끈 뒤에는 되돌리기에 대비해 **R2 → MinIO** 복사를 5분마다 실행하도록 구성하고 첫 실행이 완료된 것을 확인했습니다. 같은 날 Jenkins에서 백엔드와 사진 정리 배치의 설정도 R2로 반영해 다음 배포에도 같은 저장소를 쓰도록 했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/hangat-reverse-copy.png" "11월 30일 · R2 → MinIO 역방향 복사 첫 실행 - 5.24 MiB 전송 완료" "0.5,46.8,40.3,26" >}}

</div>

<div class="implementation-card migration-card">

### 4단계 · File in & Out과 Callog 전환 {#setup-services}

#### File in & Out 파일 저장소 무중단 전환 · k6 작업 14,760건 실패 0

**File in & Out은 롤링 배포로 MinIO에서 R2로 전환했고, 94분 동안 실행한 k6 작업 14,760건이 모두 성공했습니다.** 기존 앱이 요청을 처리하는 동안 새 버전을 준비했습니다. 새 버전이 준비되면 브라우저는 새로 발급된 서명 URL로 R2에 직접 연결했습니다.

먼저 큰 파일을 조각으로 나눠 업로드하고 백엔드 재시작 뒤에도 이어서 보낼 수 있게 했습니다. 저장소를 바꾸기 전인 11월 30일, 171 MiB 파일을 백엔드 재시작 전후로 업로드한 뒤 내려받아 해시를 대조했습니다. 이미 완료한 업로드의 조각 요청을 다시 보내면 저장소가 `NoSuchUpload`로 거절하는 것도 확인했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/resume-checksum.png" "백엔드를 재시작한 171 MiB 파일의 원본과 다운로드본 해시 비교" "0.3,68.6,7.5,14.5" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/upload-resend-404.png" "11월 30일 · 완료한 업로드의 조각 요청을 다시 보낸 응답 - NoSuchUpload로 거절" "0,8.9,32.2,3.8|37.1,8.3,62.6,4.2" >}}

12월 1일에는 기존 파일을 R2에 먼저 복사했습니다. 17개, 883,313,377바이트가 양쪽에 같은 개수와 크기로 있었고, SHA-256도 모두 일치했습니다. 이어 새로 생기는 파일을 실시간으로 따라잡도록 설정하고, R2에 아직 없는 파일을 MinIO에서 읽는 동작도 시험했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/fio-precopy-sha.png" "12월 1일 · File in & Out 사전 복사 대조 - 객체 17개, 크기와 SHA-256 모두 일치" "0.2,23.5,47.2,32.3" >}}

**같은 날 새 파드가 준비되는 순간 저장소가 전환됐습니다.** 두 저장소의 응답이 섞인 구간은 8.5초였습니다. k6는 내려받기 10,800건, 업로드 1,800건, URL을 받은 뒤 일부러 늦게 올려 전환 시점을 걸치게 한 업로드 180건을 실행했고 실패는 0건이었습니다. 마지막에 k6가 올린 파일 1,980개를 다시 내려받아 해시가 모두 일치하는지 확인했습니다. 작업 하나는 링크 발급과 전송처럼 HTTP 요청 여러 개로 이뤄집니다. 전환 직후 DB의 업로드 세션에는 새 업로드가 R2 연결 설정(`s3`)으로 기록됐습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/fio-upload-provider.png" "12월 1일 · 전환 직후 업로드 세션 - 새 업로드의 저장소 값이 s3(R2 연결 설정)" "6.8,24.8,6.3,66.2" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/fio-r2-download.png" "12월 1일 · File in & Out 다운로드 - 브라우저가 R2에서 직접 GET 200 OK(빨간 채움은 계정 식별값)" "61.9,24.4,38,2.6|61.9,42.2,17.7,4.6" >}}

#### 작은 파일의 무결성과 전환 뒤 기존 저장소 유입 확인

{{< evidence "images/projects/deploy-pipeline/evidence/csv-hash.png" "업로드 전 CSV와 다시 받은 CSV의 SHA-256 비교 결과" "0.2,61.5,8,20" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/old-ingress.png" "Sippy 종료 후 마지막 관측 구간에서 기존 MinIO 요청 수가 0인 로그" "0.2,87,99,12" >}}

#### Callog 파일 저장소를 R2에 연결 · 사진 조회 HTTP 200

**Callog는 프로필 사진의 서명 URL이 R2를 가리키도록 S3 호환 클라이언트와 URL 생성기에 R2 주소를 설정했습니다.** 버킷에서 웹 출처와 GET·PUT을 허용하고, 롤링 배포 동안 기존 파드와 새 파드가 함께 실행될 수 있도록 CPU 쿼터를 조정했습니다. 12월 2일 사진을 바꿔 R2의 HTTP 200 응답을 확인했습니다. 저장된 객체는 약 8.8 kB였습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/callog-cors.png" "Callog R2의 허용 Origin, GET·PUT 및 Content-Type 설정" "5,13,87,31" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/callog-r2-get.png" "Callog에서 프로필 사진을 바꾼 뒤 브라우저가 R2에 보낸 GET 요청과 200 OK(빨간 채움은 계정 식별값과 서명)" "48.5,38.5,19,6.5" >}}

#### File in & Out DB 전환 · 복제 상태 확인 때 지연 0초

**File in & Out은 기존 DB에 쓰기를 받는 동안 새 DB가 변경을 따라가도록 했습니다.** 12월 3일 기존 DB 안의 데이터베이스 이름을 `web`에서 `fio`로 옮겼습니다. 이어서 덤프를 복원한 뒤 File in & Out의 변경분만 실시간으로 복제했습니다. 전환 전까지 새 DB를 읽기 전용으로 두었고 한갓제주의 DB 연결은 기존 위치에 유지했습니다.

{{< evidence "images/projects/deploy-pipeline/evidence/db-rename-web-fio.png" "12월 3일 · web의 테이블을 fio로 옮기는 RENAME TABLE 문을 생성" "0.5,14,72,17.5" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/replica-readonly.png" "새 DB의 서버 번호 2와 전환 전 읽기 전용 값 1" "0.4,28,54,18" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/replica-status.png" "12월 4일 · 새 DB의 복제 상태 - GTID 기준 복제, 지연 0초, 오류 0" "10.2,11.2,30,3.2|18.5,17.5,21.7,13|23,42.9,25.5,3.2" >}}

12월 4일에는 운영과 같은 구성을 별도 네임스페이스에 만들어 두 DB에 시험 쓰기가 반영되는지 확인했습니다. 12월 5일에는 리허설 세 회차를 거친 뒤 운영에서 기존 DB의 앱 계정을 잠그고 복제 위치와 테이블을 대조한 다음 새 DB에서 쓰기를 허용했습니다. 연결 전환은 앱 로그, 새 DB의 첫 커밋 시각, k6 응답과 DB 행 대조로 확인했습니다. [운영 DB 전환과 검증](#db-cutover)

{{< evidence "images/projects/deploy-pipeline/evidence/rehearsal-status.png" "12월 4일 · 리허설 환경 상태 - 기존 DB 역할(server_id 1, 쓰기 가능)과 새 DB 역할(server_id 2, 읽기 전용), 복제 정상" "0.4,37.7,97.6,39" >}}

#### 복제 시작용 덤프(시드 덤프)와 실시간 복제 시험 녹화

{{< evidence "images/projects/deploy-pipeline/evidence/seed-coordinate.png" "시드 덤프 안의 복제 시작 위치와 덤프 완료 줄" "0.4,70.5,36.2,15.2" >}}

{{< migration-video "replication-watch" "12월 4일 · 기존 DB의 쓰기가 새 DB에 따라오는 과정" >}}

{{< migration-video "replication-load" "12월 4일 · 리허설에서 k6 쓰기와 양쪽 DB를 함께 관찰한 과정" >}}

#### 리허설 A의 연결 주소 변경

{{< migration-video "route-rehearsal" "12월 5일 · 리허설 A에서 앱 연결 주소를 교체하는 과정" >}}

[리허설 B의 HTTP 500 캡처와 영상](#db-rehearsal-errors)

#### Callog DB 이전 · 테이블 57개 대조 차이 0

**Callog는 데모 서비스 형태였고 실사용자 데이터도 없었기 때문에, 앱을 잠시 멈추고 공용 DB로 옮겼습니다.** 12월 6일 앱을 0개로 줄여 전용 DB의 세션이 0이 된 것을 확인하고 덤프를 만들었습니다. 덤프를 공용 DB에 복원한 뒤 테이블 57개를 대조해 차이가 0인 것을 확인했습니다. 두 서버의 시간대 설정이 달라 `--skip-tz-utc`를 적용했고, 복원 전후의 조직 생성 시각이 같은지 대조했습니다.

연결 주소만 공용 DB로 바꿔 앱을 다시 띄웠고, 공용 DB에 앱 세션 10개가 연결되고 웹이 HTTP 200을 반환하는 것을 확인했습니다. 이어 Jenkins 비공개 설정에서 기존 `DB_URL` 재정의를 제거했습니다. 그다음 배포에서 `cicd/helm/values-oci-k3s.yaml`의 공용 DB 주소가 적용되는지 확인했습니다.

#### Callog 사전 백업 파일 목록

{{< evidence "images/projects/deploy-pipeline/evidence/callog-inventory.png" "Callog 사전 백업의 압축 덤프·체크섬·인벤토리 파일 목록" "0.5,5,52,88" >}}

#### DB 이전 뒤 B2 측정

**File in & Out**은 운영 전환 중 요청 362건과 쓰기 121건을 대조했습니다. 아래 영상은 12월 7일 B2 첫 시도의 상황판입니다. 성능 그래프에는 같은 날 다시 측정한 데이터를 사용했습니다.

{{< migration-video "b2-monitor" "12월 7일 · B2 첫 시도의 k6 시험 실행과 운영 상황판" >}}

</div>

<div class="implementation-card migration-card">

### 5단계 · 자원 정리와 백업 복원 {#setup-cleanup}

**철거 뒤에도 서비스와 백업이 정상인지 확인했습니다.** 12월 2일에 MinIO를 철거했고, 다음 날 File in & Out에서 사진을 올려 브라우저가 R2로 보낸 PUT 요청이 200인 것을 확인했습니다. 12월 3일 정기 작업에서는 Callog 사진 8.62 KiB를 OCI에 백업했습니다. 노드의 CPU 요청 비율은 89% → 85%, 메모리 요청 비율은 39% → 37%로 줄었습니다. Kubernetes에 예약을 요청한 자원 비율입니다.

{{< evidence "images/projects/deploy-pipeline/evidence/fio-r2-upload-after-minio.png" "12월 3일 · MinIO 철거 뒤 File in & Out 업로드 - R2로 PUT 200 OK(빨간 채움은 계정 식별값과 서명)" "64,44,15.6,4.4|30.7,78.7,19.3,16.5" >}}

12월 6일에는 공용 DB의 `fio`와 `callog_demo`, 기존 DB의 `hangat`을 매일 백업하도록 설정했습니다. 수동 백업본을 임시 DB에 복원해 테이블과 행 수를 대조했습니다. Callog 57개와 한갓제주 36개 테이블은 행 수가 일치했습니다. File in & Out은 25개 테이블이 복원됐고, 그중 세 테이블에서 운영 DB의 행이 각각 두 개 더 많았습니다. 업로드 세션 번호와 시각으로 보아 백업 이후 업로드 두 건 때문으로 추정했습니다. 검증 범위는 테이블과 행 개수입니다.

{{< evidence "images/projects/deploy-pipeline/evidence/db-backup-files.png" "12월 6일 · DB 백업 실행 결과에 남은 fio·callog_demo·hangat 압축 덤프와 각각의 검사 파일" >}}

{{< evidence "images/projects/deploy-pipeline/evidence/node-requests.png" "기존 자원을 정리한 뒤 노드의 CPU·메모리 요청 비율 85%와 37%" "2,39,78,33" >}}

</div>
