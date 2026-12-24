# Ktisma task list

- [ ] Count the warnings of LaTeX, of its classes and of its packages in `ktisma check-log`. The patterns of `src/ktisma/domain/build_log.py` count fatal errors, font substitutions, overfull and underfull boxes, and error lines, but no line opening on `LaTeX Warning:`, `Class <name> Warning:` or `Package <name> Warning:`. A log holding a planted undefined reference therefore passed the check on 2026-12-24. Add each class to the zero baseline, with a planted case per class in the tests, and state in the documentation of the command which classes it counts.
