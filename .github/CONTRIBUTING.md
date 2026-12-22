# Як долучитися до AdventEngine

Коротка пам'ятка. Детально — у [docs/](../docs/README.md).

## Перед першим комітом

```bash
./advent setup          # Windows: .\advent setup
```

Команда вмикає git-хуки (форматування, перевірка комітів) і шаблон коміту `.gitmessage`,
а також показує, яких інструментів бракує. Деталі та встановлення — [Tooling.md](../docs/Tooling.md).

## Процес

1. Гілка від `dev`: `feature/<назва>`, `fix/<назва>`, `docs/<назва>`, `chore/<назва>`.
2. Код — за [правилами стилю](../docs/style/README.md). IDE з clangd підхопить `.clang-format` і `.clang-tidy` сама.
3. Коміти — у форматі Conventional Commits, англійською (шаблон `.gitmessage`).
4. Pull request у `dev` — шаблон опису підставиться автоматично.
5. Зміна поведінки рушія — рядок у `CHANGELOG.md` ([Versioning.md](../docs/Versioning.md)).
6. Важливе рішення — запис у [docs/decisions/](../docs/decisions/README.md).

Повні правила: [GitWorkflow.md](../docs/GitWorkflow.md).

## Шаблони

| Що | Де | Як працює |
|---|---|---|
| Коміт | `.gitmessage` | Вмикається `./advent setup`; формат перевіряє хук `commit-msg` |
| Pull request | `.github/pull_request_template.md` | GitHub підставляє сам |
| Issue: баг, можливість, задача, ADR | `.github/ISSUE_TEMPLATE/` | Форма при створенні issue |
| Рішення (ADR) | `docs/decisions/0000-template.md` | `./advent new adr "Назва"` |
| Документ (ADR, spec, doc, credits) | `docs/templates/`, `docs/decisions/0000-template.md` | `./advent new adr\|spec\|doc\|credits` |
| C++ / GLSL / CMake (вручну) | `docs/templates/cpp/` | Копіювання еталонного шаблону |
