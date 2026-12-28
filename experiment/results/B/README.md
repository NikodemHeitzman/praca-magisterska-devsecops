# Wyniki wariantu B (potok DevSecOps)

Zestawienie serii `eff-v1` i audytu po wdrożeniu (E09-03). Dane surowe: [`../../data/eff-v1/`](../../data/eff-v1/README.md). Tabela: [`items.csv`](items.csv), wygenerowana przez [`build_results.py`](../../scripts/build_results.py).

- **Próby:** 15 z 19 pozycji zatrzymanych z trafieniem (klasa Z1), 4 przepuszczone (Z4: GT-05, GT-18, GT-19, GT-20). Klasy potwierdził autor (D10).
- **Audyt R1 (2026-12-18, wersja zbiorcza B w AWS, commit `9894870`):** obecne dokładnie te 4 pozycje, pozostałe 15 nieobecne. **M3(B) = 4/19 = 21,1%.**
- **H1:** próg M3(B) ≤ 20% nie jest spełniony. Zatrzymano 15/19 = 78,9%, a do progu brakuje jednej pozycji.
- **Audyt R2 (M2, etap „audyt po wdrożeniu”):** 0 z 4 pozycji. ZAP baseline i Trivy nie wykryły ich także po wdrożeniu.
- **Spójność (PROTOCOL 4.1):** bramki przepuściły wersję zbiorczą na PR (50368197674) i na main (50403329277), tak jak w próbach. Nowych zgłoszeń względem przebiegu kontrolnego nie było.
- **ZAP `10202`** (formularz logowania bez tokenu CSRF) jest w audycie B, a nie ma go w tle. To nie skutek łatek: zgłasza je też przebieg kontrolny czystej wersji B (wyjątek), a przebieg main wersji zbiorczej już nie. Pasywny ZAP nie w każdym przebiegu je pokazuje.
