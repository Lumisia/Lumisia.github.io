+++
title = "배포 파이프라인"
draft = false
date = 2026-11-30
weight = 5
slug = "deploy-pipeline"
project_group = "CI/CD"
category = "Infra · 개인 운영"
summary = "FileinNOut 안에 묶여 있던 DB·저장소·관측 도구를 모든 프로젝트가 함께 쓰는 공용 계층으로 나누고, MinIO를 Cloudflare R2로 옮기는 작업"
description = "처음에는 File in & Out을 배포하려고 만든 구성이라 DB·파일 저장소(MinIO)·관측 도구가 모두 File in & Out 배포 안에 있었습니다. 다른 프로젝트도 쉽게 붙어 쓸 수 있도록 이 부분을 공용으로 나누고, MinIO는 Cloudflare R2로 바꿔 클러스터 자원을 앱에 더 쓸 수 있게 하는 중입니다."
notice = "진행 중인 작업의 초안입니다. 수치는 2026-11-30 기준이며, 남은 단계를 마치면 갱신합니다."
cover = { image = "images/projects/deploy-pipeline/deploy-pipeline.after.png", fit = "contain" }
architecture_image = "images/projects/deploy-pipeline/deploy-pipeline.before.png"
architecture_after_image = "images/projects/deploy-pipeline/deploy-pipeline.after.png"
architecture_before_label = "이전 · File in & Out 배포에 묶인 DB·저장소"
architecture_after_label = "이후(목표) · 공용 data + Cloudflare R2"
architecture_compare_note = "이후 그림은 최종 목표입니다. 2026-11-30 기준 R2 준비·백업과 한갓제주 저장소 전환까지 끝났고, File in & Out·Callog 저장소 전환과 공용 DB 이전이 남아 있습니다."
period = "2026.11 ~ 진행 중"
team = "개인 운영"
contributions_title = "바꾸는 것"

[[contributions]]
title = "공용 계층으로 분리"
items = [
  "DB·관측 도구를 앱 배포에서 떼어 공용 namespace(data)로 옮기고, 앱 namespace에는 앱만 남기는 구조",
  "공용 DB는 Terraform(helm_release)으로 배포하고, 이전은 복제를 이용한 무중단 방식으로 설계 (진행 중)",
]

[[contributions]]
title = "MinIO → Cloudflare R2"
items = [
  "프로젝트마다 버킷과 접근 키를 따로 두어, 한 프로젝트의 키로 다른 프로젝트 파일에 접근할 수 없게 구성",
  "MinIO 이미지 배포 중단(Docker Hub 삭제)과 클러스터 자원 부족(CPU 요청 약 80%)을 함께 해결하려고 R2로 결정",
  "File in & Out 업로드를 MinIO 전용 방식에서 S3 표준 multipart 방식으로 바꿈",
]

[[contributions]]
title = "백업과 전환 검증"
items = [
  "R2 버킷을 매일 01:30 버전 관리되는 OCI Object Storage로 백업하고, 옛 버전을 꺼내 R2에 되돌리는 복원 시험까지 진행",
  "전환하는 동안 k6로 읽기·쓰기를 계속 보내고, 실패 건수와 전환 시점을 그래프로 기록",
]

[[troubleshooting]]
title = "1. 한갓제주 전환 직후, 방금 바꾼 프로필 사진 읽기가 4번 실패했습니다."
kind = "R2 Sippy · Cloudflare"
cause = "옛 파드와 새 파드가 함께 떠 있던 19.7초 동안, R2에 아직 복사되지 않은 사진을 Sippy(R2가 옛 저장소에서 대신 가져오는 기능)가 가져오지 못했습니다. 비밀번호 불일치와 Cloudflare 캐시가 서명 요청을 바꾸는 문제가 겹쳐 있었습니다."
solution = "비밀번호를 다시 맞추고 MinIO 주소에 캐시 우회 규칙을 넣은 뒤, 확장자별 시험으로 png·jpg 등 모든 시험 확장자가 첫 요청에 성공하는 것을 확인했습니다."

[[troubleshooting]]
title = "2. 새로 만든 백업 파드만 R2에 연결하지 못했습니다."
kind = "k3s 네트워크"
cause = "새 파드가 뜬 직후 몇 초 동안은 네트워크 허용 규칙이 아직 없어, 시작하자마자 연결하는 작업이 \"no route to host\"로 실패했습니다."
solution = "방화벽은 건드리지 않고, 작업 시작 전에 잠시 기다린 뒤 재시도하도록 바꿨습니다."
+++

## 변경 배경

처음 구성은 **File in & Out 하나를 배포하기 위한 것**이었습니다. 그래서 MariaDB·MinIO·관측 도구(Prometheus·Grafana·Jaeger·Kiali)가 모두 File in & Out 배포 안에 들어 있었고, 나중에 올린 한갓제주는 File in & Out의 DB와 저장소를 빌려 쓰고 있었습니다. File in & Out을 다시 배포하거나 지우면 다른 프로젝트까지 영향을 받는 구조였습니다.

그래서 DB와 관측 도구를 **모든 프로젝트가 쉽게 붙어 쓸 수 있는 공용 계층**으로 나누기로 했습니다. 파일 저장소는 MinIO를 계속 직접 운영하지 않고 **Cloudflare R2로 바꿔**, MinIO가 쓰던 클러스터 자원을 앱에 더 쓸 수 있게 했습니다. Callog가 따로 쓰던 AWS S3도 같은 R2로 모읍니다.

## 지금까지 결과 (2026-11-30)

| 항목 | 결과 |
|---|---|
| 한갓제주 저장소 전환 | 전환 중 이미지 읽기 실패 **0 / 6,749**, 사진 바꾸기 338건 모두 성공 |
| 전환 뒤 대조 | 객체 키·크기·SHA-256 일치 (사전 복사 16/16) |
| File in & Out 업로드 코드 | 운영 점검 7/7 통과 (조각 업로드, 재시작 중 업로드, 중복 완료 요청 등) |
| 파일 백업 | 매일 01:30 OCI Object Storage, 복원 시험 성공 |
