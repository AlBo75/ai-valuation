# AI Valuation — Windows MVP 0.3

## Цель этой версии
Подготовлена конфигурация для сборки единого Windows-установщика NSIS:
- Electron + React UI;
- FastAPI backend, упаковываемый в `backend.exe` через PyInstaller;
- SQLite и локальная папка документов;
- Electron Builder собирает `AI_Valuation_Setup_0.3.0.exe`.

## Сборка на Windows
Требуется Windows 10/11 x64, Python 3.11+, Node.js 20 LTS, npm.
1. Распакуйте проект.
2. Откройте PowerShell в папке проекта.
3. Выполните: `Set-ExecutionPolicy -Scope Process Bypass`
4. Выполните: `./build_windows.ps1`
5. Установщик появится в `frontend/release/`.

## Автоматическая сборка через GitHub Actions
В репозитории есть `.github/workflows/windows-build.yml`. После загрузки проекта в GitHub откройте Actions → Build Windows installer → Run workflow. GitHub соберёт Windows EXE и сохранит его как Artifact.

## Запуск установленной программы
После установки приложение запускает backend.exe самостоятельно. Отдельные BAT-файлы, Python и Node.js на компьютере конечного пользователя не нужны.

## Локальные данные
SQLite и документы сохраняются в `%LOCALAPPDATA%/AI Valuation`, отдельно от папки программы. Обновление приложения не должно затрагивать пользовательские данные.

## Функции прототипа
Работают карточки компаний, проекты, локальная SQLite, загрузка документов и список документов. Извлечение показателей, Ollama/Qwen, provenance, финансовый движок и оценка акций ещё не реализованы в приложении.

## Важно
Этот исходный проект содержит конфигурацию Windows-сборки, но сам EXE не был собран и протестирован в Windows в этой среде. Для получения EXE запустите `build_windows.ps1` на Windows или используйте GitHub Actions.
