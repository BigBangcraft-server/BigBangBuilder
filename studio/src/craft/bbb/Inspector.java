package craft.bbb;

import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import net.minecraft.client.Screenshot;
import net.minecraft.client.Minecraft;
import net.minecraft.client.main.Main;
import static craft.bbb.Mailbox.require;

/** Runs alongside a dedicated, private vanilla client. Never controls a desktop session. */
public final class Inspector {
  final Path root = Path.of(System.getProperty("bbb.dir"));
  final String endpoint = System.getProperty("bbb.endpoint");
  final AtomicBoolean scheduled = new AtomicBoolean();
  Mailbox.Task task;
  int tick, index;
  final List<double[]> trail = new ArrayList<>();
  public static void main(String[] args) {
    var inspector=new Inspector();
    require(inspector.endpoint.matches("127\\.0\\.0\\.1:[0-9]{4,5}"),"Local endpoint only");
    var thread=new Thread(inspector::worker,"BBB-Inspection");
    thread.setDaemon(true);
    thread.start();
    Main.main(args);
  }
  void worker() {
    while(true) try{
      Thread.sleep(50);
      var m=Minecraft.getInstance();
      if(m==null || !m.isRunning() || !scheduled.compareAndSet(false,true))continue;
      m.execute(()->{try{ step(m); } finally {scheduled.set(false);} });
    }catch(Exception e){scheduled.set(false);}
  }
  void finish(Minecraft m,Object result){
    m.options.keyUp.setDown(false);
    m.options.keyJump.setDown(false);
    task.finish(result);
    task=null;
  }
  void step(Minecraft m) {
    try{
      var p=m.player;
      if(p==null || m.getCurrentServer()==null || !endpoint.equals(m.getCurrentServer().ip)){
        if(task!=null)finish(m,Map.of("error","Disconnected"));
        return;
      }
      m.options.pauseOnLostFocus=false;
      if(task==null){
        task=Mailbox.poll(root,"client");
        if(task==null)return;
        tick=index=0;
        trail.clear();
      }
      task.validate();
      tick++;
      var q=task.request();
      var at=new double[]{p.getX(),p.getY(),p.getZ()};
      switch(q.get("op").getAsString()){
        case "cap" -> finish(m,Map.of("protocol",2,"mode","inspector","server",endpoint,"position",at));
        case "stop" -> {finish(m,Map.of("stopping",true)); m.stop();}
        case "capture" -> {
          if(tick<24)return;
          var path=root.resolve(UUID.randomUUID()+".png");
          if(m.gui.screen()!=null || m.gui.overlay()!=null)return;
          var request=task;
          task=null;
          Screenshot.takeScreenshot(m.gameRenderer.mainRenderTarget(), shot->{
            try(shot){
              shot.writeToFile(path);
              request.finish(Map.of("image",path.getFileName().toString(),"at",at));
            }catch(Exception e){request.fail(e);}
          });
        }
        case "walk" -> {
          if(tick<10)return;
          require(!p.isSpectator() && !p.getAbilities().flying,"No flight");
          var points=q.getAsJsonArray("points");
          if(tick%3==1)trail.add(at);
          if(index>=points.size() || tick>q.get("ticks").getAsInt()){
            trail.add(at);
            finish(m,Map.of("reached",index,"passed",index==points.size(),"trail",trail));
            return;
          }
          var a=points.get(index).getAsJsonArray();
          double dx=a.get(0).getAsDouble()-p.getX(), dz=a.get(2).getAsDouble()-p.getZ(),dy=a.get(1).getAsDouble()-p.getY();
          boolean reached=Math.hypot(dx,dz)<0.32 && Math.abs(dy)<0.45;
          if(reached) index++;
          else {p.setYRot((float)Math.toDegrees(Math.atan2(-dx,dz))); p.setXRot(0);}
          m.options.keyUp.setDown(!reached);
          m.options.keyJump.setDown(!reached && dy>0.62 && p.onGround());
        }
        default -> throw new IllegalArgumentException("Invalid inspector action");
      }
    }catch(Exception e){if(task!=null)finish(m,Map.of("error",e.toString()));else e.printStackTrace();}
  }
}
