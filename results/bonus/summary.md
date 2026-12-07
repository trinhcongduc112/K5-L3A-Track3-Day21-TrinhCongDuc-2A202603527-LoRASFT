# Bonus (sinh bởi tools/summarize.py)

## Bonus · mọi adapter trên cùng dev task IDs

Mỗi dòng: một thư mục results/bonus/<tên>. Chỉ so các dòng có cùng `limit` (cùng task IDs).

| run | r | α | lr | target | contracts | trainable | rows | train phút | loss cuối | tool·zero pass^k | tool·zero pass^1 | tool tok/solved | sql·few pass^k | sql·zero pass^k | limit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | — | — | — | — | — | — | — | 0.0 | — | 0.17 | — | — | 0.10 | — | 30 |
| both | 16 | 32 | 0.0002 | all-linear | tool+sql | 10,092,544 | 1407 | 14.7 | 0.0008 | 0.97 | 0.98 | 3,054 | 0.80 | 1.00 | 30 |
| lr5e-4 | 16 | 32 | 0.0005 | all-linear | tool | 10,092,544 | 1040 | 11.7 | 0.0036 | 1.00 | 1.00 | 2,986 | 0.37 | — | 30 |
| lr5e-5 | 16 | 32 | 5e-05 | all-linear | tool | 10,092,544 | 1040 | 11.8 | 0.0049 | 0.93 | 0.97 | 3,029 | 0.00 | — | 30 |
| main | 16 | 32 | 0.0002 | all-linear | tool | 10,092,544 | 1040 | 11.4 | 0.004 | 0.97 | 0.98 | 2,996 | 0.33 | 0.00 | 30 |
| qv-r72 | 72 | 144 | 0.0002 | ['q_proj', 'v_proj'] | tool | 10,321,920 | 1040 | 9.5 | 0.0032 | 0.97 | 0.97 | 2,956 | 0.20 | — | 30 |
| r4 | 4 | 32 | 0.0002 | all-linear | tool | 2,523,136 | 1040 | 11.8 | 0.0055 | 1.00 | 1.00 | 2,986 | 0.30 | — | 30 |
| r64 | 64 | 32 | 0.0002 | all-linear | tool | 40,370,176 | 1040 | 12.0 | 0.0052 | 1.00 | 1.00 | 2,986 | 0.13 | — | 30 |
