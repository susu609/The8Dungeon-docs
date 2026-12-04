package preview;

import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** Design fixture for GuiMaker, not installed in the actual mod. */
public final class CharacterCreationV2 extends Screen {
    private static final int GOLD=0xFFE0C48A, TEXT=0xFFD8D0BD, MUTED=0xFFA79D88,
            GREEN=0xFF9BBF81, RED=0xFFD28B7A, EDGE=0xFF655744, BG=0xFF1B1916;
    private static final ResourceLocation SKIN = new ResourceLocation("minecraft", "textures/entity/player/wide/steve.png");
    private record Option(String id, String name, String description, int cost, String texture, int count, int stat) {}
    private static final List<Option> OPTIONS = List.of(
        new Option("sword","Iron Sword","Basic melee weapon",4,"iron_sword",1,-1),
        new Option("wood_sword","Wooden Sword","Cheap melee weapon",1,"wooden_sword",1,-1),
        new Option("bread","Bread x5","Food for the journey",2,"bread",5,-1),
        new Option("torch","Torch x16","Light the dungeon",1,"torch",16,-1),
        new Option("armor","Leather Tunic","Basic body armor",3,"leather_chestplate",1,-1),
        new Option("strong","Strong","STR +1",3,null,0,0),
        new Option("healthy","Healthy","CON +1",3,null,0,2),
        new Option("quick","Quick","SPD +1",3,null,0,4),
        new Option("lucky","Lucky","LCK +1",3,null,0,6),
        new Option("night","Night Vision","See better in darkness",4,null,0,-1),
        new Option("weak","Weak","STR -1",-3,null,0,0),
        new Option("frail","Frail","CON -1",-3,null,0,2),
        new Option("slow","Slow","SPD -1",-3,null,0,4),
        new Option("unlucky","Unlucky","LCK -1",-3,null,0,6),
        new Option("glutton","Glutton","More hunger",-2,null,0,-1)
    );
    private final String tab, characterClass;
    private final Set<String> chosen;
    private final int scroll, points;
    private final int[] stats = {5,5,5,5,5,5,5};
    public CharacterCreationV2(String tab, String characterClass, String selected, int scroll) {
        super(Component.literal("CREATE CHARACTER"));
        this.tab=tab; this.characterClass=characterClass; this.scroll=scroll;
        chosen=new LinkedHashSet<>();
        if (!selected.isBlank()) chosen.addAll(Arrays.asList(selected.split(",")));
        for (String id:chosen) if (OPTIONS.stream().noneMatch(o->o.id.equals(id))) throw new IllegalArgumentException("Unknown selection: "+id);
        List<Option> selectedOptions=OPTIONS.stream().filter(o->chosen.contains(o.id)).toList();
        if (selectedOptions.stream().filter(o->o.texture==null && o.cost>0).count()>2 ||
            selectedOptions.stream().filter(o->o.cost<0).count()>2) throw new IllegalArgumentException("At most two traits of each sign");
        for (Option o:selectedOptions) {
            if (o.stat>=0) {
                if (selectedOptions.stream().anyMatch(other->other.stat==o.stat && other.cost*o.cost<0))
                    throw new IllegalArgumentException("Opposing traits");
                stats[o.stat]+=Integer.signum(o.cost);
            }
        }
        points=10+(characterClass.equals("classless")?5:0)-selectedOptions.stream().mapToInt(Option::cost).sum();
    }
    private int left=12, top=38, side=142;
    private int right(){return left+side+10;}
    private int rightEnd(){return width-12;}
    private int bottom(){return height-33;}
    private void text(GuiGraphics g,String s,int x,int y,int color){g.drawString(font,Component.literal(s),x,y,color);}
    private void center(GuiGraphics g,String s,int x,int y,int color){g.drawCenteredString(font,Component.literal(s),x,y,color);}
    private void panel(GuiGraphics g,int x,int y,int w,int h,int color){
        g.fill(x,y,x+w,y+h,EDGE); g.fill(x+1,y+1,x+w-1,y+h-1,color);
    }
    private void button(String name,int x,int y,int w,int h,boolean active,boolean selected){
        Button b=Button.builder(Component.literal(name),ignored->{}).bounds(x,y,w,h).build();
        b.active=active; b.setFocused(selected); addRenderableWidget(b);
    }
    @Override protected void init(){
        String[] names={"Class","Equipment","Traits","Review"};
        int w=(rightEnd()-right()-12)/4;
        for(int i=0;i<names.length;i++) button(names[i],right()+4+i*(w+1),top+4,w,18,true,tab.equals(names[i].toLowerCase(java.util.Locale.ROOT)));
        button("Back",left,height-27,62,20,true,false);
        button("Reset",width-232,height-27,62,20,true,false);
        button("Next >",width-166,height-27,62,20,!tab.equals("review"),false);
        button("Start Game",width-100,height-27,88,20,points>=0,false);
    }
    private void skin(GuiGraphics g,int x,int y){
        // Front-facing UV regions of the real 64x64 wide player skin, no 3D claim.
        part(g,x+16,y,8,8,8,8,2);
        part(g,x+16,y,40,8,8,8,2);
        part(g,x+16,y+16,20,20,8,12,2);
        part(g,x+8,y+16,44,20,4,12,2);
        part(g,x+32,y+16,36,52,4,12,2);
        part(g,x+16,y+40,4,20,4,12,2);
        part(g,x+24,y+40,20,52,4,12,2);
    }
    private void part(GuiGraphics g,int x,int y,int u,int v,int w,int h,int scale){
        g.blit(SKIN,x,y,w*scale,h*scale,u,v,w,h,64,64);
    }
    private void icon(GuiGraphics g,Option o,int x,int y){
        // GuiMaker renders the flat item layers referenced by the vanilla model JSON.
        ItemStack stack = new ItemStack(switch(o.texture) {
            case "iron_sword" -> Items.IRON_SWORD;
            case "wooden_sword" -> Items.WOODEN_SWORD;
            case "bread" -> Items.BREAD;
            case "torch" -> Items.TORCH;
            case "leather_chestplate" -> Items.LEATHER_CHESTPLATE;
            default -> throw new IllegalArgumentException("Unsupported preview item: "+o.texture);
        },o.count);
        g.renderItem(stack,x,y);
        g.renderItemDecorations(font,stack,x,y);
    }
    private void summary(GuiGraphics g){
        panel(g,left,top,side,bottom()-top,BG);
        text(g,"YOUR CHARACTER",left+7,top+6,GOLD);
        int px=left+(side-48)/2;
        panel(g,left+7,top+18,side-14,70,0xFF28241D);
        skin(g,px,top+21);
        center(g,characterClass.equals("classless")?"Classless":"Rogue",left+side/2,top+92,GOLD);
        text(g,"MAX HP  "+stats[2]*4,left+8,top+102,RED);
        g.fill(left+8,top+112,left+side-8,top+115,0xFF713932);
        String[] names={"STR","DEX","CON","INT","SPD","CHA","LCK"};
        for(int i=0;i<7;i++){
            int y=top+118+i*9;
            text(g,names[i],left+8,y,MUTED);
            g.fill(left+32,y+2,left+side-25,y+6,0xFF39342C);
            g.fill(left+32,y+2,left+32+(side-57)*stats[i]/10,y+6,stats[i]>5?GREEN:stats[i]<5?RED:0xFFAB9971);
            text(g,Integer.toString(stats[i]),left+side-17,y,TEXT);
        }
        int y=bottom()-19, x=left+8;
        List<Option> items=OPTIONS.stream().filter(o->o.texture!=null && chosen.contains(o.id)).toList();
        for(int i=0;i<6;i++){
            panel(g,x+i*20,y,18,18,0xFF11100E);
            if(i<items.size()) icon(g,items.get(i),x+i*20+1,y+1);
        }
    }
    private void row(GuiGraphics g,String name,String desc,String cost,int y,boolean selected,boolean positive){
        int x=right()+6,w=rightEnd()-x-6;
        panel(g,x,y,w,26,selected?0xFF413624:0xFF28241F);
        text(g,name,x+7,y+4,selected?GOLD:TEXT);
        text(g,desc,x+7,y+15,MUTED);
        text(g,cost,x+w-40,y+9,positive?GREEN:GOLD);
    }
    private void details(GuiGraphics g){
        int x=right(), y=top+28, w=rightEnd()-x;
        panel(g,x,top,w,bottom()-top,BG);
        text(g,switch(tab){case "class"->"SELECT YOUR CLASS";case "equipment"->"STARTING EQUIPMENT";case "traits"->"POSITIVE / NEGATIVE TRAITS";default->"CHARACTER SUMMARY";},x+7,y,GOLD);
        int start=y+15, end=bottom()-18;
        g.enableScissor(x+2,start,rightEnd()-2,end);
        if(tab.equals("class")){
            row(g,"Classless","Neutral stats. No class skills.","+5 CP",start,characterClass.equals("classless"),true);
            row(g,"Rogue","Specialized skills (planned).","0 CP",start+30,characterClass.equals("rogue"),false);
            text(g,"Spend points on gear or personal traits.",x+7,start+70,MUTED);
        }else if(tab.equals("equipment") || tab.equals("traits")){
            int i=0;
            for(Option o:OPTIONS){
                if(tab.equals("equipment")!=(o.texture!=null)) continue;
                int yy=start+i++*29-scroll;
                int off=o.texture!=null?22:0;
                row(g,(chosen.contains(o.id)?"[x] ":"[ ] ")+o.name,o.description,
                    (o.cost<0?"+":"-")+Math.abs(o.cost)+" CP",yy,chosen.contains(o.id),o.cost<0);
                if(off>0){
                    // Draw actual icon in reserved right-side space, before the price.
                    icon(g,o,rightEnd()-67,yy+5);
                }
            }
        }else{
            text(g,"Class: "+(characterClass.equals("classless")?"Classless":"Rogue"),x+7,start,TEXT);
            text(g,"Remaining CP: "+points,x+7,start+13,points<0?RED:GREEN);
            int yy=start+28-scroll;
            for(Option o:OPTIONS) if(chosen.contains(o.id)){text(g,o.name+"  "+(o.cost<0?"+":"-")+Math.abs(o.cost)+" CP",x+7,yy,TEXT);yy+=12;}
        }
        g.disableScissor();
        text(g,points<0?"Over budget":tab.equals("traits")?"Max 2 positive and 2 negative traits":"Unspent CP will be discarded.",x+7,bottom()-12,points<0?RED:MUTED);
    }
    @Override public void render(GuiGraphics g,int mouseX,int mouseY,float partialTick){
        renderBackground(g);
        text(g,"THE8DUNGEON",left,7,MUTED);
        text(g,"CREATE CHARACTER",left,21,GOLD);
        text(g,"POINTS LEFT",width-95,7,MUTED);
        text(g,points+" CP",width-95,21,points<0?RED:GOLD);
        g.fill(left,33,width-12,34,EDGE);
        summary(g); details(g);
        super.render(g,mouseX,mouseY,partialTick);
    }
}
