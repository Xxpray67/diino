import time

from dino_environment import DinoEnvironment
from dino_controller import DinoController


def main():
    env = DinoEnvironment(headless=False)
    try:
        env.start()
        controller = DinoController(env)
        print("=" * 58)
        print("DINOAI ЗАПУЩЕН. ДИНОЗАВР УПРАВЛЯЕТСЯ АВТОМАТИЧЕСКИ.")
        print("Закрой окно Chrome или нажми Ctrl+C для остановки.")
        print("=" * 58)

        last_report = 0.0
        while True:
            state, message = controller.update()
            now = time.time()
            if now - last_report >= 0.25 or message.startswith(("JUMP", "DUCK START", "GAME OVER")):
                score = state.get("score", 0)
                speed = state.get("speed", 0)
                print(f"Очки: {score:5} | Скорость: {speed:5.2f} | {message}")
                last_report = now

            if state.get("status") == "DEAD":
                print(f"Игра окончена. Итоговый счёт: {state.get('score', 0)}")
                break
            time.sleep(0.008)

    except KeyboardInterrupt:
        print("\nОстановка DinoAI...")
    finally:
        env.close()
        print("DinoAI остановлен.")


if __name__ == "__main__":
    main()
