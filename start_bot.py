import subprocess
import sys
import os
import time
import logging

# Настройка логирования для start_bot.py
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('start_bot.log', encoding='utf-8')
    ])
logger = logging.getLogger(__name__)

def run_bot():
    """Запускает main.py как дочерний процесс."""
    logger.info("Попытка запуска main.py...")
    try:
        # Используем sys.executable для запуска Python-скрипта
        # Это гарантирует, что будет использоваться тот же интерпретатор Python,
        # который запустил start_bot.py
        process = subprocess.Popen([sys.executable, 'main.py'], cwd=os.path.dirname(os.path.abspath(__file__)))
        logger.info(f"main.py запущен с PID: {process.pid}")
        return process
    except FileNotFoundError:
        logger.error("Ошибка: main.py не найден. Убедитесь, что файл находится в той же директории.")
        return None
    except Exception as e:
        logger.error(f"Ошибка при запуске main.py: {e}")
        return None

if __name__ == "__main__":
    bot_process = None
    try:
        bot_process = run_bot()
        if bot_process:
            # Ждем завершения процесса бота
            bot_process.wait()
            logger.info(f"main.py завершил работу с кодом: {bot_process.returncode}")
            sys.exit(bot_process.returncode)
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Получен сигнал KeyboardInterrupt (Ctrl+C). Завершение start_bot.py.")
        if bot_process and bot_process.poll() is None: # Если процесс бота еще запущен
            logger.info("Завершение дочернего процесса main.py...")
            bot_process.terminate() # Отправляем SIGTERM
            try:
                bot_process.wait(timeout=5) # Ждем 5 секунд
            except subprocess.TimeoutExpired:
                logger.warning("main.py не завершился в течение 5 секунд, принудительное завершение.")
                bot_process.kill() # Отправляем SIGKILL
    except Exception as e:
        logger.critical(f"Критическая ошибка в start_bot.py: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("start_bot.py завершает работу.")
