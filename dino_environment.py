import time
from playwright.sync_api import sync_playwright

GAME_URL = "https://wayou.github.io/t-rex-runner/"


class DinoEnvironment:
    """Запускает Chrome Dino и предоставляет состояние игры."""

    def __init__(self, game_url=GAME_URL, headless=False):
        self.game_url = game_url
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.page = None

    def start(self):
        print("[ENV] Запускаем Chrome...")
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            channel="chrome",
            headless=self.headless,
            args=["--disable-extensions"]
        )
        self.page = self.browser.new_page(
            viewport={"width": 1000, "height": 600},
            device_scale_factor=1
        )
        self.page.goto(self.game_url, wait_until="domcontentloaded", timeout=60000)
        self.page.locator("canvas").first.wait_for(state="visible", timeout=20000)
        self.page.wait_for_function(
            "() => !!(window.Runner && window.Runner.instance_)",
            timeout=20000
        )
        self.start_game()
        return self

    def start_game(self):
        canvas = self.page.locator("canvas").first
        canvas.click()
        for _ in range(4):
            state = self.get_state()
            if state.get("playing"):
                print("[ENV] Игра запущена.")
                return
            self.page.keyboard.press("Space")
            self.page.wait_for_timeout(250)
        state = self.get_state()
        if not state.get("playing"):
            raise RuntimeError(
                "Игра загрузилась, но не перешла в режим игры. "
                f"Состояние Runner: {state}"
            )

    def get_state(self):
        return self.page.evaluate("""() => {
            const runner = window.Runner && window.Runner.instance_;
            if (!runner) return {status: 'NO_RUNNER', playing: false};
            const trex = runner.tRex;
            const obstacles = (runner.horizon && runner.horizon.obstacles) || [];
            const dinoX = Number(trex.xPos || 0);
            const dinoWidth = Number(trex.config && trex.config.WIDTH || 44);
            return {
                status: runner.crashed ? 'DEAD' : (runner.playing ? 'OK' : 'NOT_PLAYING'),
                playing: !!runner.playing,
                crashed: !!runner.crashed,
                score: Math.floor((runner.distanceRan || 0) / 10),
                speed: Number(runner.currentSpeed || 0),
                jumping: !!trex.jumping,
                ducking: !!trex.ducking,
                dino_x: dinoX,
                dino_width: dinoWidth,
                obstacles: obstacles.map(o => ({
                    type: (o.typeConfig && o.typeConfig.type) || o.type || 'UNKNOWN',
                    distance: Number(o.xPos || 0) - (dinoX + dinoWidth),
                    width: Number(o.width || 0),
                    y: Number(o.yPos || 0)
                })).sort((a, b) => a.distance - b.distance)
            };
        }""")

    def jump(self):
        self.page.keyboard.up("ArrowDown")
        self.page.keyboard.press("Space")

    def duck(self):
        self.page.keyboard.down("ArrowDown")

    def release_duck(self):
        self.page.keyboard.up("ArrowDown")

    def close(self):
        try:
            if self.browser:
                self.browser.close()
        finally:
            if self.playwright:
                self.playwright.stop()
