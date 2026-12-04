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
            public static Component literal(String text) { return new Component("$literal:" + text); }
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
    "net.minecraft.resources.ResourceLocation": """
        public record ResourceLocation(String namespace, String path) {
            public ResourceLocation(String id) { this(id.contains(":") ? id.split(":",2)[0] : "minecraft", id.contains(":") ? id.split(":",2)[1] : id); }
            @Override public String toString() { return namespace + ":" + path; }
        }""",
    "net.minecraft.world.item.Item": """
        public record Item(String id) {}""",
    "net.minecraft.world.item.Items": """
        public class Items {
            public static final Item IRON_SWORD=new Item("minecraft:iron_sword"),
                WOODEN_SWORD=new Item("minecraft:wooden_sword"), BREAD=new Item("minecraft:bread"),
                TORCH=new Item("minecraft:torch"), LEATHER_CHESTPLATE=new Item("minecraft:leather_chestplate");
        }""",
    "net.minecraft.world.item.ItemStack": """
        public record ItemStack(Item item, int count) {
            public ItemStack(Item item) { this(item,1); }
            public int getCount() { return count; }
            public Item getItem() { return item; }
        }""",
    "net.minecraft.client.gui.GuiGraphics": """
        import net.minecraft.network.chat.Component;
        import net.minecraft.resources.ResourceLocation;
        import net.minecraft.world.item.ItemStack;
        public class GuiGraphics {
            public void renderItem(ItemStack stack,int x,int y) {
                System.out.printf("item\\t%s\\t%d\\t%d%n",stack.getItem().id(),x,y);
            }
            public void renderItemDecorations(Object font,ItemStack stack,int x,int y) {
                if(stack.getCount()!=1) System.out.printf("item_count\\t%d\\t%d\\t%d%n",stack.getCount(),x,y);
            }
            public void blit(ResourceLocation id,int x,int y,int u,int v,int w,int h) {
                blit(id,x,y,(float)u,(float)v,w,h,256,256);
            }
            public void fill(int x1,int y1,int x2,int y2,int color) {
                System.out.printf("fill\\t%d\\t%d\\t%d\\t%d\\t%d%n",x1,y1,x2,y2,color);
            }
            public void blit(ResourceLocation id,int x,int y,int w,int h,float u,float v,int uw,int vh,int tw,int th) {
                System.out.printf(java.util.Locale.ROOT,"blit\\t%s\\t%d\\t%d\\t%d\\t%d\\t%s\\t%s\\t%d\\t%d\\t%d\\t%d%n",id,x,y,w,h,u,v,uw,vh,tw,th);
            }
            public void blit(ResourceLocation id,int x,int y,float u,float v,int w,int h,int tw,int th) {
                blit(id,x,y,w,h,u,v,w,h,tw,th);
            }
            public void enableScissor(int x1,int y1,int x2,int y2) {
                System.out.printf("scissor\\t%d\\t%d\\t%d\\t%d%n",x1,y1,x2,y2);
            }
            public void disableScissor() { System.out.println("unscissor"); }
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


def trace(repo, jdk, width, height, mouse_x, mouse_y, preview=None, state=()):
    with TemporaryDirectory(prefix="gui-maker-") as directory:
        root = Path(directory)
        paths = []
        stubs = dict(STUBS)
        if preview is not None:
            stubs["preview.Runner"] = """
                public class Runner {
                    public static void main(String[] args) {
                        var screen = new CharacterCreationV2(args[4], args[5], args[6], Integer.parseInt(args[7]));
                        screen.initialize(Integer.parseInt(args[0]), Integer.parseInt(args[1]));
                        screen.render(new net.minecraft.client.gui.GuiGraphics(), Integer.parseInt(args[2]), Integer.parseInt(args[3]), 0);
                    }
                }"""
            paths.append(preview)
        for name, body in stubs.items():
            package, short_name = name.rsplit(".", 1)
            path = root / (short_name + ".java")
            path.write_text(f"package {package};\n{body}", encoding="utf-8")
            paths.append(path)
        subprocess.run([jdk / "javac", "--release", "17", "-encoding", "UTF-8",
                        "-d", root, *paths, repo / SCREEN, repo / CLASSES], check=True)
        output = subprocess.check_output([jdk / "java", "-cp", root, "preview.Runner",
                                          *map(str, (width, height, mouse_x, mouse_y)), *state], text=True)
        return [line.split("\t") for line in output.splitlines()]
