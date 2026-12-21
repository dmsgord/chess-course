#!/bin/zsh
# Собрать и выложить курс на GitHub Pages (ветка gh-pages). Запуск: npm run deploy
set -e
cd "$(dirname "$0")/.."
npx vitest run
.venv/bin/python tools/content/slop_check.py > /dev/null || { echo "Тексты не прошли проверку ВП:ПРГЕН: .venv/bin/python tools/content/slop_check.py --list"; exit 1; }
npx vite build
touch dist/.nojekyll
cd dist
rm -rf .git
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C .. config user.name)" -c user.email="$(git -C .. config user.email)" commit -q -m "Публикация $(date '+%Y-%m-%d %H:%M')"
git push -q -f "$(git -C .. remote get-url origin)" gh-pages
rm -rf .git
echo "Опубликовано: https://dmsgord.github.io/chess-course/"
