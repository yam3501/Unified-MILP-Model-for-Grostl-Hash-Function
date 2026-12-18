# Unified MILP Model for Grøstl Hash Function
A Python/HiGHS implementation of a unified MILP model to search for a truncated differential path in the Grøstl hash function.

---
The model is based on the approach described in New Automated Approaches in Cryptanalysis.

---
## What this project does
- Implements the unified MILP model in Python
- Uses HiGHS as the MILP solver
- Searches for a truncated differential path through 11 rounds of Grøstl-512
- Extracts the resulting active-byte patterns

---
## Requirements
- Python 3
- HiGHS

---
## Running
Generate the model:
```
python hehe.py
```
Solve the model using HiGHS:
```
highs unified.lp --solution_file unified.txt
```
Analyse the generated solution and save the result:
```
python analyse.py | tee result.txt
```

---
## Current Status
Work in progress.

---
## Reference
Phuong-Hoa Nguyen, New Automated Approaches in Cryptanalysis.

---
