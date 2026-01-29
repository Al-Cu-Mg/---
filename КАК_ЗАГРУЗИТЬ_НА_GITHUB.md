# Как загрузить проект на GitHub

## Шаг 1: Создайте репозиторий на GitHub

1. Зайдите на [github.com](https://github.com) и войдите в аккаунт.
2. Нажмите **«+»** в правом верхнем углу → **«New repository»**.
3. Укажите:
   - **Repository name**: например `ship-monitoring` или `Практика-СИИ`.
   - **Description** (по желанию): «Система мониторинга судов в порту (YOLO)».
   - **Public**.
   - **НЕ** ставьте галочку «Add a README» — репозиторий должен быть пустым.
4. Нажмите **«Create repository»**.

## Шаг 2: Инициализация Git и первый коммит (если ещё не сделано)

Откройте терминал в папке проекта и выполните:

```bash
cd "/Users/dmitrij/Desktop/Практика СИИ"

# Инициализация репозитория
git init

# Добавить все файлы (игнорируются те, что в .gitignore)
git add .

# Первый коммит
git commit -m "Initial commit: система мониторинга судов в порту"
```

## Шаг 3: Привязать удалённый репозиторий и отправить код

Замените `ВАШ_ЛОГИН` и `ИМЯ_РЕПОЗИТОРИЯ` на свои данные с GitHub.

```bash
# Добавить удалённый репозиторий (подставьте свой URL)
git remote add origin https://github.com/ВАШ_ЛОГИН/ИМЯ_РЕПОЗИТОРИЯ.git

# Переименовать ветку в main (если нужно)
git branch -M main

# Отправить код на GitHub
git push -u origin main
```

**Пример:** если ваш логин `dmitrij` и репозиторий `ship-monitoring`:

```bash
git remote add origin https://github.com/dmitrij/ship-monitoring.git
git branch -M main
git push -u origin main
```

## Если GitHub просит авторизацию

- **По паролю:** логин и пароль больше не принимаются. Нужен **Personal Access Token (PAT)**.
  1. GitHub → **Settings** → **Developer settings** → **Personal access tokens** → **Tokens (classic)**.
  2. **Generate new token**, отметьте право `repo`.
  3. При `git push` в поле пароля вставьте этот токен.

- **По SSH:** если настроен ключ:
  ```bash
  git remote add origin git@github.com:ВАШ_ЛОГИН/ИМЯ_РЕПОЗИТОРИЯ.git
  git push -u origin main
  ```

## Что не попадёт в репозиторий (указано в .gitignore)

- Папка `venv/`
- Файлы `*.db`
- Содержимое `data/uploads/`, `data/results/`, `reports/`
- Служебные и личные файлы (.env, .DS_Store и т.п.)

В репозитории останутся только исходный код, конфиги и документация.
