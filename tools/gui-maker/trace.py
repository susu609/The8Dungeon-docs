"""Run the real CharacterScreen with a small recording API in place of Forge."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path("src/main/java/net/susu609/the8dungeon")
SCREEN = SOURCE / "client/gui/screens/CharacterScreen.java"
CLASSES = SOURCE / "character/CharacterClass.java"

STUBS = {
    "org.jetbrains.annotations.Nullable": "public @interface Nullable {}",
    "net.minecraft.network.chat.Component": """
        public record Component(String key) {
            public static Component translatable(String key) { return new Component(key); }
        }""",
    "net.minecraft.network.chat.CommonComponents": """
        public class CommonComponents {
            public static final Component GUI_BACK = Component.translatable("gui.back");
        }""",
    "net.minecraft.client.gui.components.Button": """
        import java.util.function.Consumer;
        import net.minecraft.network.chat.Component;
        public class Button {
            public Component label;
            public int x, y, w, h;
            public boolean active = true, visible = true;
            private boolean focused;
            public void setFocused(boolean focused) { this.focused = focused; }
            public boolean isFocused() { return focused; }
            public static Button builder(Component label, Consumer<Button> click) {
                Button button = new Button(); button.label = label; return button;
            }
            public Button bounds(int x, int y, int w, int h) {
                this.x=x; this.y=y; this.w=w; this.h=h; return this;
            }
            public Button build() { return this; }
        }""",
    "net.minecraft.client.gui.GuiGraphics": """
        import net.minecraft.network.chat.Component;
        public class GuiGraphics {
            public void drawCenteredString(Object f, Component c, int x, int y, int color) {
                System.out.printf("center\\t%s\\t%d\\t%d\\t%d%n",c.key(),x,y,color);
            }
            public void drawString(Object f, Component c, int x, int y, int color) {
                System.out.printf("text\\t%s\\t%d\\t%d\\t%d%n",c.key(),x,y,color);
            }
        }""",
    "net.minecraft.client.gui.screens.Screen": """
        import java.util.ArrayList;
        import net.minecraft.client.gui.GuiGraphics;
        import net.minecraft.client.gui.components.Button;
        import net.minecraft.network.chat.Component;
        public class Screen {
            public int width, height;
            protected final Component title;
            protected final Object font = new Object();
            private final ArrayList<Button> buttons = new ArrayList<>();
            protected Screen(Component title) { this.title = title; }
            protected void init() {}
            public void initialize(int w, int h) { width = w; height = h; init(); }
            protected void addRenderableWidget(Button button) { buttons.add(button); }
            protected void renderBackground(GuiGraphics g) { System.out.println("background"); }
            public void render(GuiGraphics g, int mx, int my, float tick) {
                for (Button b : buttons) {
                    if (!b.visible) continue;
                    boolean hover = mx>=b.x && mx<b.x+b.w && my>=b.y && my<b.y+b.h;
                    System.out.printf("button\\t%s\\t%d\\t%d\\t%d\\t%d\\t%b\\t%b\\t%b%n",
                                      b.label.key(),b.x,b.y,b.w,b.h,hover,b.active,b.isFocused());
                }
            }
            public void onClose() {}
        }""",
    "net.susu609.the8dungeon.client.gui.ScreenUtil": """
        import net.minecraft.client.gui.screens.Screen;
        public class ScreenUtil { public static void open(Screen screen) {} }""",
    "preview.Runner": """
        import net.minecraft.client.gui.GuiGraphics;
        import net.susu609.the8dungeon.client.gui.screens.CharacterScreen;
        public class Runner {
            public static void main(String[] args) {
                var screen = new CharacterScreen(null, selected -> {});
                screen.initialize(Integer.parseInt(args[0]), Integer.parseInt(args[1]));
                screen.render(new GuiGraphics(), Integer.parseInt(args[2]), Integer.parseInt(args[3]), 0);
            }
        }""",
}


def trace(repo, jdk, width, height, mouse_x, mouse_y):
    with TemporaryDirectory(prefix="gui-maker-") as directory:
        root = Path(directory)
        paths = []
        for name, body in STUBS.items():
            package, short_name = name.rsplit(".", 1)
            path = root / (short_name + ".java")
            path.write_text(f"package {package};\n{body}", encoding="utf-8")
            paths.append(path)
        subprocess.run([jdk / "javac", "--release", "17", "-encoding", "UTF-8",
                        "-d", root, *paths, repo / SCREEN, repo / CLASSES], check=True)
        output = subprocess.check_output([jdk / "java", "-cp", root, "preview.Runner",
                                          *map(str, (width, height, mouse_x, mouse_y))], text=True)
        return [line.split("\t") for line in output.splitlines()]
