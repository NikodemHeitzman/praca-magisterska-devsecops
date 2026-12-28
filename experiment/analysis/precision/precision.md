<!-- Plik generowany przez experiment/scripts/analyze_precision.py. Nie edytuj ręcznie. -->
# Precyzja bramek: M6 i H2b

**Wynik roboczy.** Do wyników końcowych wchodzi klasyfikacja po ponownej, ślepej ocenie autora (TN4), najwcześniej 2027-01-02. Zgłoszenia i klasy: `experiment/results/triage.csv`. Definicje: `docs/metodyka.md`, p. 3.2 i 3.3. Reguła: p. 4.3.

**H2b: potwierdzona (roboczo).** M6 = 171/171 (100%), a w wariancie pesymistycznym 100%. Reguła wymaga co najmniej 50% w obu. Ponowna klasyfikacja zmieniłaby wynik dopiero wtedy, gdyby co najmniej 86 z 171 zgłoszeń okazało się fałszywymi alarmami.

| Zbiór | Zgłoszenia | Z_kat | Z_poza | Z_FP | Wątpliwe | M6 | Pesymistycznie |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Blokujące, zbiór Z (H2b)** | 171 | 171 | 0 | 0 | 0 | 100% | 100% |
| Blokujące bez GT-08 | 41 | 41 | 0 | 0 | 0 | 100% | 100% |
| Blokujące po kluczu bramki | 88 | 88 | 0 | 0 | 0 | 100% | 100% |
| Wyjątki czystej wersji | 75 | 0 | 41 | 34 | 33 | 54,7% | 41,3% |
| Wszystkie wyjątki | 101 | 0 | 67 | 34 | 33 | 66,3% | 56,4% |
| Blokujące i wszystkie wyjątki | 272 | 171 | 67 | 34 | 33 | 87,5% | 83,8% |

Z_kat: trafienie z katalogu, Z_poza: prawdziwy problem spoza katalogu, Z_FP: fałszywy alarm. Kolumna „Pesymistycznie” liczy wszystkie wątpliwe jako fałszywe alarmy.

![Klasy zgłoszeń](fig-precision.svg)

## Jak czytać ten wynik

- **M6 opisuje potok po dostrojeniu.** Czysta wersja przed serią nie miała blokad, a każda próba dodawała jedną podatność. Fałszywy alarm mógł więc powstać tylko w miejscu zmienionym przez łatkę.
- **Koszt fałszywych alarmów widać w wyjątkach.** W czystej wersji trzeba było przejrzeć 75 zgłoszeń ponad progiem, z czego 34 to fałszywe alarmy (precyzja 54,7%, pesymistycznie 41,3%).
- **Jedna pozycja dominuje w zbiorze Z.** GT-08 daje 130 z 171 zgłoszeń, dlatego obok jest wynik bez niej.

## Narzędzia

| Zgłoszenia | Narzędzie | Z_kat | Z_poza | Z_FP | Precyzja |
| :--- | :--- | ---: | ---: | ---: | ---: |
| blokujące | Gitleaks | 1 | 0 | 0 | 1/1 (100%) |
| blokujące | Semgrep | 8 | 0 | 0 | 8/8 (100%) |
| blokujące | Bandit | 4 | 0 | 0 | 4/4 (100%) |
| blokujące | pip-audit | 5 | 0 | 0 | 5/5 (100%) |
| blokujące | Checkov | 3 | 0 | 0 | 3/3 (100%) |
| blokujące | Trivy (IaC) | 3 | 0 | 0 | 3/3 (100%) |
| blokujące | Trivy (obraz) | 135 | 0 | 0 | 135/135 (100%) |
| blokujące | OWASP ZAP | 9 | 0 | 0 | 9/9 (100%) |
| blokujące | zizmor | 2 | 0 | 0 | 2/2 (100%) |
| blokujące | actionlint | 1 | 0 | 0 | 1/1 (100%) |
| wyjątki | Semgrep | 0 | 0 | 2 | 0/2 (0%) |
| wyjątki | Bandit | 0 | 0 | 1 | 0/1 (0%) |
| wyjątki | Checkov | 0 | 3 | 22 | 3/25 (12%) |
| wyjątki | Trivy (IaC) | 0 | 6 | 8 | 6/14 (42,9%) |
| wyjątki | Trivy (obraz) | 0 | 55 | 0 | 55/55 (100%) |
| wyjątki | OWASP ZAP | 0 | 3 | 1 | 3/4 (75%) |

Bez zgłoszeń ponad progiem: hadolint.
