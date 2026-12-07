# Kết quả bước 3

Ghép từ results/bonus/{base,main} bởi tools/assemble_compare.py: 30 dev task đầu mỗi contract, k = 3, temperature 0.7, live (lần chạy 3_compare.py trên đủ 60 task bị CUDA OOM).

| run | contract | mode | pass^1 | pass^k | format | prompt tok/call | tok/solved | label |
|---|---|---|---|---|---|---|---|---|
| base-tool-zero | tool | zero | 0.22 | 0.17 | 1.00 | 948 | 8066 | live |
| base-tool-few | tool | few | 0.37 | 0.33 | 1.00 | 1921 | 10985 | live |
| base-sql-few | sql | few | 0.19 | 0.10 | 0.64 | 471 | 2671 | live |
| adapted-tool-zero | tool | zero | 0.98 | 0.97 | 1.00 | 1030 | 2996 | live |
| adapted-sql-few | sql | few | 0.36 | 0.33 | 1.00 | 471 | 1450 | live |

```json
{
 "trained_contract": "tool",
 "best_base_prompt": "few",
 "k": 3,
 "pass_k": {
  "base_best": 0.3333,
  "adapted": 0.9667
 },
 "tokens_per_solved": {
  "base_best": 10985,
  "adapted": 2996
 },
 "regression": {
  "contract": "sql",
  "base": 0.1,
  "adapted": 0.3333,
  "delta": 0.2333
 },
 "n_tasks_per_contract": 30,
 "assembled_from": [
  "results/bonus/base/base-tool-zero.json",
  "results/bonus/base/base-tool-few.json",
  "results/bonus/base/base-sql-few.json",
  "results/bonus/main/adapted-tool-zero.json",
  "results/bonus/main/adapted-sql-few.json"
 ]
}
```
