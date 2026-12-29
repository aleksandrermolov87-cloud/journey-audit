# Пример: аудит экранов «Замена потерянной карты»

Вымышленный банк, вымышленные макеты и дизайн-система. Ссылка на Figma условная и не откроется.

- `journey-map.md` — карта пути и видение владельца
- `source/mockups.html` — исходник 7 экранов, `source/design-system.md` — фрагмент дизайн-системы
- `audit/` — результат: находки пяти аудиторов, вердикт, спецификации целей
- `audit/flow/` — карта пути: `flow.json` сейчас, `after.json` после исправлений

Собрать страницу с экранами:

```bash
python3 skills/journey-audit/scripts/journey_check.py page examples/card-reissue-screens/audit --lang ru
```

Она появится в `audit/report/index.html`.
