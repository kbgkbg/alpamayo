# 씬 목록

`side_view_4.csv` (2027-01-01): 옆을 봐야 하는 교차로 씬 4개. **모델을 달리기 전에** 골랐다.

고른 방법

1. NuRec 26.01의 labels.json에서 `intersection`이 붙은 씬만 남겼다.
2. `public_2601_eval_filtered`와 `curated_val`에 모두 있는 씬만 남겼다(60개). `curated_val`은 도로가 `curated_train`과 겹치지 않는다. 나중에 학습은 `curated_train`에서만 고른다.
3. 별도 채점 규칙(data/scenario_rules)이 필요한 씬은 뺐다.
4. 좌회전, 우회전, 정지, 차선 변경 후보 15개의 기록 영상(사람 운전)을 보고 종류마다 하나씩 골랐다.

차이가 날 만한 씬을 일부러 모은 목록이라, 전체 성능을 대표하지 않는다.
