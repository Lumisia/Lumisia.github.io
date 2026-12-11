+++
title = "배포 파이프라인"
draft = false
date = 2026-11-30
weight = 5
slug = "deploy-pipeline"
project_group = "CI/CD"
category = "Infra · 개인 운영"
period = "2026.11 ~ 진행 중"
team = "개인 운영"
summary = "배포한 이미지의 커밋을 추적하고, 앱과 공용 데이터 계층을 따로 관리하도록 OCI 배포 구조를 바꿨습니다."
description = "File in & Out의 백엔드·프론트엔드·웹소켓을 같은 커밋으로 배포하도록 Jenkins와 Helm을 구성했습니다. 앱 배포와 데이터 관리를 분리해, 운영에서 배포한 이미지와 연결된 DB를 각각 확인할 수 있게 했습니다."
cover = { image = "images/projects/deploy-pipeline/deploy-pipeline.before.png", fit = "contain" }

architecture_image = "images/projects/deploy-pipeline/deploy-pipeline.before.png"
architecture_after_image = "images/projects/deploy-pipeline/deploy-pipeline.after.png"
architecture_before_label = "이전 · File in & Out 배포에 묶인 DB와 저장소"
architecture_after_label = "목표 · 공용 DB와 Cloudflare R2"
architecture_compare_note = "목표 구성에는 관측 도구 공용화도 포함합니다. 이번에 적용한 범위는 File in & Out과 Callog의 공용 DB 이전, 세 서비스의 R2 적용입니다."

contributions_title = "바꾸는 것"


[[contributions]]
title = "운영 이미지에서 배포한 커밋을 확인"
items = ["Jenkins가 main 커밋의 앞 12자리로 백엔드·프론트엔드·웹소켓 이미지에 같은 태그를 붙입니다.", "Helm 배포가 끝나면 백엔드·프론트엔드·웹소켓의 롤아웃 상태를 각각 확인합니다."]

[[contributions]]
title = "운영 설정이 적용되는 순서를 고정"
items = ["Helm 기본값, OCI 환경 설정, Jenkins의 비공개 설정 순서로 적용합니다.", "같은 키가 겹치면 마지막 값이 적용됩니다. DB 주소처럼 배포 결과를 바꾸는 설정은 재배포한 뒤 실제 연결을 확인합니다."]

[[contributions]]
title = "서비스 배포와 저장소를 분리"
items = ["공용 MariaDB를 data 네임스페이스에 독립 배포하고, R2는 서비스별 버킷과 접근 키로 나눕니다.", "관측 도구 공용화는 목표 구성에 포함돼 있습니다."]

[[contributions]]
title = "백업이 복원되는지 확인"
items = ["R2 파일은 매일 01:30에 OCI Object Storage에 버전별로 보관합니다.", "파일의 이전 버전을 R2로 복구했습니다. DB 덤프는 임시 DB에 복원해 테이블과 행 수를 대조했습니다."]
+++

## 변경 배경

**File in & Out의 배포 구성이 다른 서비스의 데이터 운영에도 영향을 줄 수 있었습니다.** 한갓제주가 File in & Out 네임스페이스의 MariaDB와 MinIO를 함께 사용했습니다. 관측 도구인 Prometheus, Grafana, Jaeger, Kiali도 같은 배포에 있었습니다.

**앱과 데이터의 변경 주기를 분리했습니다.** File in & Out과 Callog의 데이터를 별도 네임스페이스의 공용 DB에 모았습니다. File in & Out과 한갓제주의 파일은 MinIO에서 R2로 옮겼고, Callog는 R2에 연결했습니다. 배포를 확인할 때는 **세 이미지의 커밋 태그와 Kubernetes의 준비 상태**를 각각 봅니다. 공용화가 끝난 범위는 아래 v1 표에 정리했습니다.

## v1 {#v1}

**세 서비스가 R2를 사용하고, File in & Out과 Callog가 공용 MariaDB에 연결됩니다.** v1은 2026년 12월 8일까지 적용하고 검증한 운영 구성입니다. 한갓제주 DB는 기존 위치에 있고 관측 도구 공용화는 목표 구성에 남아 있습니다.

<table class="project-comparison">
<caption>v1 운영 구성 비교</caption>
<thead><tr><th scope="col">항목</th><th scope="col">기존 구성</th><th scope="col">v1에서 바뀐 점과 확인한 결과</th></tr></thead>
<tbody>
<tr><th scope="row">배포 버전 확인</th><td data-label="기존 구성">백엔드·프론트엔드·웹소켓이 각각 별도의 이미지로 실행됩니다.</td><td data-label="v1에서 바뀐 점과 확인한 결과">Jenkins가 세 이미지에 같은 커밋 태그를 붙입니다. File in &amp; Out Helm 리비전 55의 세 이미지가 같은 태그를 사용했고 백엔드의 버전 확인 응답도 일치했습니다.</td></tr>
<tr><th scope="row">DB 관리</th><td data-label="기존 구성">File in &amp; Out의 MariaDB를 한갓제주가 공유했고, Callog는 전용 DB를 사용했습니다.</td><td data-label="v1에서 바뀐 점과 확인한 결과">File in &amp; Out과 Callog를 별도 네임스페이스의 공용 MariaDB에 연결했습니다. 한갓제주는 기존 DB를 사용합니다.</td></tr>
<tr><th scope="row">파일 저장소</th><td data-label="기존 구성">File in &amp; Out과 한갓제주는 MinIO를 사용했습니다.</td><td data-label="v1에서 바뀐 점과 확인한 결과">File in &amp; Out과 한갓제주는 기존 앱을 운영하면서 파일 저장소를 Cloudflare R2로 전환했고, Callog는 R2에 연결했습니다. 기존 MinIO와 대조 파드를 정리한 뒤 노드 CPU 요청 비율은 89% → 85%, 메모리 요청 비율은 39% → 37%였습니다.</td></tr>
<tr><th scope="row">전환과 백업 검증</th><td data-label="기존 구성">앱과 DB·파일 저장소가 같은 배포에 묶여 있었습니다.</td><td data-label="v1에서 바뀐 점과 확인한 결과">File in &amp; Out DB 쓰기 응답 121건을 새 DB 행과 대조했고, 데모 서비스인 Callog는 계획 중단 방식으로 옮겨 테이블 57개의 대조 차이가 0이었습니다. 파일의 이전 버전과 DB 덤프도 복원했습니다.</td></tr>
</tbody>
</table>

**전환 뒤 File in & Out의 k6 측정에서 집계 작업 8,056건 중 실패는 0건이었습니다.** 12월 8일에 1 MiB와 10 MiB를 각각 세 번 시험한 결과입니다.
