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

Замените `ВАШ_ЛОГИН` и `ИМЯ_РЕПОЗИТОРИЯ` на свои данные с GitHub (например логин `Al-Cu-Mg`, репозиторий `ship-monitoring`).

Если при `git remote add origin ...` появится **«error: remote origin already exists»** — значит адрес уже задан. Тогда просто поменяйте URL:

```bash
# Заменить URL удалённого репозитория (подставьте свой!)
git remote set-url origin https://github.com/ВАШ_ЛОГИН/ИМЯ_РЕПОЗИТОРИЯ.git

# Проверить
git remote -v

# Отправить код
git push -u origin main
```

При **первой** настройке (когда origin ещё нет):

```bash
git remote add origin https://github.com/ВАШ_ЛОГИН/ИМЯ_РЕПОЗИТОРИЯ.git
git branch -M main
git push -u origin main
```

## Если GitHub просит авторизацию

**Важно:** обычный пароль от аккаунта GitHub при `git push` больше не работает. Нужен **Personal Access Token (PAT)**.

### Как создать токен

1. Зайдите на [github.com](https://github.com) → ваш профиль (правый верхний угол) → **Settings**.
2. В левом меню внизу: **Developer settings** → **Personal access tokens** → **Tokens (classic)**.
3. **Generate new token (classic)**. При запросе пароля введите пароль от GitHub.
4. **Note:** например «Практика СИИ». Срок — по желанию (30 days / 90 days / No expiration).
5. Отметьте галочку **repo** (полный доступ к репозиториям).
6. Внизу нажмите **Generate token**. Скопируйте токен сразу — потом его не покажут.

### Как использовать токен при push

При команде `git push`:
- **Username:** ваш логин GitHub (например `Al-Cu-Mg`).
- **Password:** вставьте **токен** (не пароль от входа).

Токен можно один раз сохранить в «связке ключей» (Keychain) на Mac — тогда при следующих push пароль спрашивать не будет.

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
