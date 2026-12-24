import asyncio
import signal
import os
import sys
import logging

logger = logging.getLogger(__name__)

class BotManager:
    def __init__(self, bot, dp):
        self.bot = bot
        self.dp = dp
        self.running = True

    async def run_bot(self):
        """Запускает бота в режиме polling."""
        logger.info("Starting bot polling...")
        try:
            await self.dp.start_polling(self.bot)
        except asyncio.CancelledError:
            logger.info("Bot polling cancelled.")
        except Exception as e:
            logger.error(f"Error during bot polling: {e}", exc_info=True)
        finally:
            await self.bot.session.close()
            logger.info("Bot session closed.")
            self.running = False

    @staticmethod
    def kill_existing_bot_processes():
        """
        Пытается найти и завершить другие запущенные процессы бота.
        Это очень грубый метод и может быть опасен.
        В продакшене лучше использовать более надежные механизмы управления процессами (systemd, Docker).
        """
        logger.warning("Attempting to kill existing bot processes. This is a crude method.")
        current_pid = os.getpid()
        cmd = f"pgrep -f 'python.*{os.path.basename(sys.argv[0])}'"
        try:
            import subprocess
            output = subprocess.check_output(cmd, shell=True).decode().strip()
            pids = [int(p) for p in output.split('\n') if p.strip()]
            for pid in pids:
                if pid != current_pid:
                    logger.info(f"Killing existing bot process with PID: {pid}")
                    os.kill(pid, signal.SIGTERM)
        except Exception as e:
            logger.warning(f"Could not kill existing processes: {e}")

    @staticmethod
    def setup_signal_handlers():
        """Настраивает обработчики сигналов для корректного завершения."""
        def signal_handler(signum, frame):
            logger.info(f"Signal {signum} received. Shutting down...")
            # Get the current running loop and stop it
            loop = asyncio.get_event_loop()
            loop.stop()

        if sys.platform != "win32": # Signals are different/limited on Windows
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
        else:
            logger.warning("Signal handlers are limited on Windows. Use Ctrl+C to stop.")
