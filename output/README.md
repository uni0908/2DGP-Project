# output 보존 목록

2026-12-13 사용자 요청으로 미사용 이전 버전·비교 시안·중복 ZIP을 정리했다. 게임에서 읽는 경로는 변경하지 않았다.

## 게임에서 사용 중

| 폴더 | 용도 |
| --- | --- |
| `player-sprites-v6/` | 플레이어 동작·패링 그래픽 |
| `player-bullet-v1/` | 플레이어 총알 |
| `pencil-sparkles-v1/` | 발사·피격·패링 성공 효과 |
| `basic-enemy/outputs/` | 문어 v2·개구리·고양이 로봇 시트 3장 |
| `air-shooter-sheet-v1/` | 비행 사격 적 |
| `air-shooter-bullets-v1/` | 일반탄·패링탄 |
| `boss1-sprites-v2/` | 보스1 몸체·공격 효과 |
| `boss2_final_v1/` | 보스2 몸체 |
| `boss2-projectiles-v1/` | 보스2 탄환 |
| `ufo-boss-final-v1/` | 최종 UFO 몸체 |
| `ufo-projectiles-v1/` | UFO 공격 |

적용 폴더 내부의 제작 원본·프롬프트·검증 자료는 유지한다. 렌더링에 사용하는 PNG와 JSON은 함께 보존해야 한다.

## 미적용 최신안·계획

- `powerup-icons-character-v3/`: 일반 아이템 아이콘 최신안. 게임 미적용.
- `forest-map-hatched-v1/`: 숲 타일 최신 검토안. 게임 미적용.
- `forest-map-plan/`: 맵 설계 자료.

## 적용본의 원본·제작 자료

- `forest_map_3600x540_layers.zip`: 현재 숲 레이어의 원본 묶음.
- `HP_bar`: `assets/images/items/player-hp.png`의 원본.
- `item-doodle.png`: 낙서 에셋 제작 원본.
- `map_sample.png`: `assets/images/forest-sample/background.png`의 원본.
- `doodle_wars_sfx/`: `assets/sounds/`에 복사한 효과음과 합성 코드·미리듣기.

## 정리 내역

미사용 파일 280개, 약 342.82 MiB를 삭제했다. 이전 플레이어 v1~v5와 웅크리기 시안, 보스1 v1, 보스2 초안·미리보기, UFO v2~v5 및 재디자인 시안, 미사용 숲 맵·스타일 시안, 이전 아이템 아이콘 2종, 중복 ZIP 10개와 이전 문어 시트 2장이 대상이다. 활성 폴더와 보류 자료는 합계 88개 파일, 약 75.91 MiB였으며 이 안내 파일은 그 이후 추가했다.

PRD의 과거 개발 기록에는 삭제한 시안 경로가 남아 있을 수 있다. 현재 적용 여부는 위 목록과 실제 코드의 참조 경로를 기준으로 확인한다.
