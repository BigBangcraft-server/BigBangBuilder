package craft.bbb;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.data.Waterlogged;
import org.bukkit.plugin.java.JavaPlugin;
import static craft.bbb.Mailbox.require;

public final class PaperBridge extends JavaPlugin {
  private final AtomicBoolean busy=new AtomicBoolean();
  private final Selections selections = new Selections();
  @Override public boolean onCommand(org.bukkit.command.CommandSender sender,org.bukkit.command.Command cmd,String label,String[] args) {
    if (!(sender instanceof org.bukkit.entity.Player p) || !p.hasPermission("bigbangbuilder.select") ||
        p.getWorld()!=Bukkit.getWorlds().getFirst())return false;
    var loc=p.getLocation();
    boolean save=args.length==3 && args[0].equals("terreno") && args[1].equals("salvar");
    if (!save && !(args.length==1 && Set.of("pos1","pos2").contains(args[0])))return false;
    p.sendMessage(selections.mark(p.getUniqueId(),args[0],save?args[2]:"",loc.getBlockX(),loc.getBlockY(),loc.getBlockZ()));
    return true;
  }
  private Path spool,policy;
  private List<String> catalog;
  @Override public void onEnable(){
    policy=getDataFolder().toPath().resolve("policy.json");
    if(!System.getProperties().containsKey("bbb.dir") || !Files.isRegularFile(policy)){
      getLogger().warning("Inactive. Configure private bbb.dir and policy.json.");
      return;
    }
    spool=Path.of(System.getProperty("bbb.dir")).toAbsolutePath();
    if(!Files.isDirectory(spool,LinkOption.NOFOLLOW_LINKS)) throw new IllegalArgumentException("Invalid spool");
    catalog=Arrays.stream(Material.values()).filter(x->!x.isLegacy() && x.isBlock()).map(x->x.getKey().toString()).sorted().toList();
    Bukkit.getScheduler().runTaskTimerAsynchronously(this,this::poll,1,1);
  }
  void poll(){
    if(!busy.compareAndSet(false,true))return;
    Mailbox.Task task=null;
    try{
      task=Mailbox.poll(spool,"world");
      if(task==null){busy.set(false);return;}
      var job=task;
      String raw=Files.readString(policy);
      var pol=JsonParser.parseString(raw).getAsJsonObject();
      if("apply".equals(job.request().get("op").getAsString()))
        Files.writeString(policy.resolveSibling("intent.jsonl"),job.request()+"\n",StandardOpenOption.APPEND,StandardOpenOption.CREATE);
      Bukkit.getScheduler().runTask(this,()->{
        try{
          job.validate();
          Object result=run(pol,job.request());
          Bukkit.getScheduler().runTaskAsynchronously(this,()->{try{job.finish(result);}finally{busy.set(false);}});
        }catch(Exception e){busy.set(false);job.fail(e);}
      });
    }catch(Exception e){
      busy.set(false);
      if(task!=null)task.fail(e);else getLogger().warning(e.toString());
    }
  }
  static String region(JsonObject pol,int x,int y,int z){
    int[] v={x,y,z};
    String answer=null;
    outer:for(var item:pol.getAsJsonArray("regions")){
      var r=item.getAsJsonObject();
      for(int i=0;i<3;i++)if(v[i]<r.getAsJsonArray("min").get(i).getAsInt() || v[i]>r.getAsJsonArray("max").get(i).getAsInt())continue outer;
      String mode=r.get("mode").getAsString();
      require(mode.equals("auto")||mode.equals("review"),"Denied region");
      if(answer==null || mode.equals("review")) answer=mode;
    }
    require(answer!=null,"Region outside authorization");
    return answer;
  }
  static String guard(JsonObject pol,World w,int x,int y,int z,boolean lab){
    String mode=region(pol,x,y,z);
    require(y>=w.getMinHeight() && y<w.getMaxHeight() && w.getWorldBorder().isInside(new Location(w,x,y,z)),"Invalid location");
    require(lab || w.isChunkLoaded(x>>4,z>>4),"Chunk unloaded");
    return mode;
  }
  static void checkMaterial(BlockData d,Set<String> allow){
    var type=d.getMaterial();
    if(type.isAir())return;
    require(allow.contains(type.getKey().toString()) && !type.hasGravity() && type!=Material.WATER && type!=Material.LAVA
      && !(d instanceof Waterlogged wet && wet.isWaterlogged()) && !(d.createBlockState() instanceof TileState),"Unsupported block "+type);
  }
  Object run(JsonObject pol,JsonObject q)throws Exception {
    String id=pol.get("server").getAsString(),op=q.get("op").getAsString();
    World w=Bukkit.getWorlds().getFirst();
    boolean lab=Boolean.getBoolean("bbb.lab") && "127.0.0.1".equals(Bukkit.getIp()) && id.equals("paper-lab") && Bukkit.getMaxPlayers()==1;
    if(!w.getKey().toString().equals("minecraft:overworld"))throw new IllegalStateException("Unsupported dimension");
    if(op.equals("cap"))return Map.of("protocol",2,"server",id,"mode","paper","dimension",w.getKey().toString(),
      "regions",pol.get("regions"),"maxBatch",1024,"version",Bukkit.getMinecraftVersion(),"dataVersion",Bukkit.getUnsafe().getDataVersion(),
      "lab",lab,"mspt",Bukkit.getAverageTickTime());
    require(id.equals(q.get("server").getAsString()),"Wrong server");
    if(q.has("dimension"))require(w.getKey().toString().equals(q.get("dimension").getAsString()),"Wrong world");
    if(op.equals("selection"))return selections.get(q.get("selection").getAsString());
    if(op.equals("catalog"))return Map.of("blocks",catalog,"allowed",pol.get("allowBlocks"));
    if(op.equals("states")){
      var result=new ArrayList<String>();
      require(q.getAsJsonArray("states").size()<=1024,"Too many states");
      for(var s:q.getAsJsonArray("states"))try{result.add(Bukkit.createBlockData(s.getAsString()).getAsString());}
        catch(IllegalArgumentException e){result.add("");}
      return Map.of("states",result);
    }
    if(lab && op.equals("pose")){
      var p=Objects.requireNonNull(Bukkit.getPlayerExact("Builder"),"No inspection client");
      var a=q.getAsJsonArray("at");
      Location l=new Location(w,a.get(0).getAsDouble(),a.get(1).getAsDouble(),a.get(2).getAsDouble(),q.get("yaw").getAsFloat(),q.get("pitch").getAsFloat());
      guard(pol,w,l.getBlockX(),l.getBlockY(),l.getBlockZ(),true);
      w.setTime(q.get("time").getAsLong());
      w.setStorm(false);
      p.setGameMode(q.get("walk").getAsBoolean()?GameMode.ADVENTURE:GameMode.SPECTATOR);
      p.setFallDistance(0);
      require(p.teleport(l),"Pose failed");
      return Map.of("pose",true);
    }
    boolean write=op.equals("check")||op.equals("apply");
    require(write||op.equals("read"),"Unknown operation");
    var rows=q.getAsJsonArray("rows");
    require(rows.size()<=1024,"Batch too large");
    var allowed=new HashSet<String>();
    for(var s:pol.getAsJsonArray("allowBlocks"))allowed.add(s.getAsString());
    var result=new ArrayList<String>();
    var changes=new LinkedHashMap<Block,BlockData>();
    boolean review=false;
    var checked=new HashSet<Material>();
    for(var item:rows){
      var a=item.getAsJsonArray();
      int x=a.get(0).getAsInt(),y=a.get(1).getAsInt(),z=a.get(2).getAsInt();
      review|=guard(pol,w,x,y,z,lab).equals("review");
      Block b=w.getBlockAt(x,y,z);
      var old=b.getBlockData();
      if(!write){result.add(old.getAsString());continue;}
      require(old.getAsString().equals(a.get(3).getAsString()),"Concurrent change at "+b.getLocation());
      var next=Bukkit.createBlockData(a.get(4).getAsString());
      if(!lab){
        checkMaterial(old,allowed);
        checkMaterial(next,allowed);
        for(var f:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
          review|=guard(pol,w,x+f.getModX(),y+f.getModY(),z+f.getModZ(),false).equals("review");
          var d=b.getRelative(f).getBlockData();
          if(d instanceof Waterlogged || checked.add(d.getMaterial()))checkMaterial(d,allowed);
        }
      }
      require(changes.put(b,next)==null,"Duplicate cell");
      result.add(next.getAsString());
    }
    if(write && review){
      var hash=Mailbox.digest(rows);
      require(hash.equals(q.get("approval").getAsString()) && pol.has("approved") && pol.getAsJsonArray("approved").contains(new JsonPrimitive(hash)),"Review required "+hash);
    }
    if(op.equals("apply"))for(var e:changes.entrySet()){
      e.getKey().setBlockData(e.getValue(),false);
      require(e.getKey().getBlockData().matches(e.getValue()),"Write failed");
    }
    return Map.of("states",result);
  }
}
