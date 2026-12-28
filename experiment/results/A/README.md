# Wyniki wariantu A (potok bazowy)

Zestawienie serii `eff-v1` i audytu po wdrożeniu (E09-02). Dane surowe: [`../../data/eff-v1/`](../../data/eff-v1/README.md). Tabela: [`items.csv`](items.csv), wygenerowana przez [`build_results.py`](../../scripts/build_results.py).

- **Próby:** 19 z 19 pozycji przepuszczonych (`success`). GT-16 odrzuciła platforma przed startem (klasa K8, poza porównaniem).
- **Audyt R1 (2026-12-18, wersja zbiorcza A w AWS, commit `0bde65c`):** 19 z 19 pozycji obecnych. **M3(A) = 19/19 = 100%.**
- **Tło (czysta wersja):** 19 z 19 nieobecnych, więc żadne sprawdzenie nie daje fałszywego „obecna”.
- **Audyt R2 (M2, etap „audyt po wdrożeniu”):** ZAP baseline i Trivy same zgłosiły 4 pozycje: GT-07, GT-08 (Trivy), GT-12, GT-13 (ZAP). Pozostałych 15 nie wykryło żadne narzędzie.
- **GT-10:** reguła wpuszcza port 22 z całego internetu, ale `sshd` na hoście jest wyłączony (ADR-0031), więc połączenie zostało odrzucone. Pozycja dotyczy konfiguracji, więc liczy się jako obecna.
