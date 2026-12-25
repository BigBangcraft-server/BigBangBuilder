package craft.bbb;
import com.google.gson.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

// Private local spool. External servers opt in with a JVM property AND an operator-owned policy.
public class Bridge implements ModInitializer {
  static final Map<String,Selections> selections = new HashMap<>();
  static final String OVERWORLD = "minecraft:overworld";
  static final String NETHER = "minecraft:the_nether";
  static final String END = "minecraft:the_end";
  static String dimension(JsonObject value) {
    check(value.has("dimension") && value.get("dimension").isJsonPrimitive()
        && value.getAsJsonPrimitive("dimension").isString(), "Explicit dimension required");
    String dim = str(value,"dimension");
    check(Set.of(OVERWORLD, NETHER, END).contains(dim), "Unsupported dimension");
    return dim;
  }
  static ServerLevel level(MinecraftServer server, String dimension) {
    var key = switch (dimension) {
      case OVERWORLD -> Level.OVERWORLD;
      case NETHER -> Level.NETHER;
      case END -> Level.END;
      default -> throw new IllegalArgumentException("Unsupported dimension");
    };
    return Objects.requireNonNull(server.getLevel(key), "Dimension unavailable");
  }
  static Selections selections(String dimension) {
    return selections.computeIfAbsent(dimension, Selections::new);
  }
  static int mark(net.minecraft.commands.CommandSourceStack src,String cmd,String name) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
    var player=src.getPlayerOrException();
    String dimension = player.level().dimension().location().toString();
    if(!Set.of(OVERWORLD, NETHER, END).contains(dimension)) return 0;
    BlockPos pos=player.blockPosition();
    var msg=selections(dimension).mark(player.getUUID(),cmd,name,pos.getX(),pos.getY(),pos.getZ());
    src.sendSuccess(() -> net.minecraft.network.chat.Component.literal(msg),false);
    return 1;
  }
  static final boolean local = Boolean.getBoolean("bbb.studio");
  static final Path dir = Path.of(System.getProperty("bbb.dir", "bbb")).toAbsolutePath();
  static final Gson gson = new Gson();
  static final Path policy = Path.of("config", "bigbangbuilder.json");
  static final String AIR = "minecraft:air";
  static String str(JsonObject o, String k) {
    return o.get(k).getAsString();
  }
  static BlockPos pos(JsonArray a) {
    int[] xyz = new int[3];
    for (int i = 0; i < xyz.length; i++) {
      JsonPrimitive raw = a.get(i).getAsJsonPrimitive();
      check(raw.isNumber() && raw.getAsString().matches("-?(0|[1-9][0-9]{0,7})"),
          "Integer coordinate required");
      xyz[i] = Integer.parseInt(raw.getAsString());
    }
    check(Math.abs(xyz[0]) < 30000000 && Math.abs(xyz[2]) < 30000000,
          "Coordinate out of range");
    return new BlockPos(xyz[0], xyz[1], xyz[2]);
  }
  static int[] xyz(BlockPos p) {
    return new int[] {p.getX(), p.getY(), p.getZ()};
  }
  static JsonObject err(Exception e) {
    JsonObject o = new JsonObject();
    o.addProperty("error", e.toString());
    return o;
  }
  static void check(boolean v, String msg) {
    if (!v)
      throw new IllegalArgumentException(msg);
  }
  record Task(Path reply, JsonObject body) {
    void finish(Object obj) {
      try {
        Path tmp = reply.resolveSibling(reply.getFileName() + ".temp");
        Files.writeString(tmp, gson.toJson(obj));
        Files.move(tmp, reply, StandardCopyOption.ATOMIC_MOVE);
      } catch (IOException e) {
        e.printStackTrace();
      }
    }
  }
  static Task take(String channel) {
    if (!Files.isDirectory(dir))
      return null;
    try (var files = Files.newDirectoryStream(dir, channel + "-*.in")) {
      for (Path p : files) {
        String n = p.getFileName().toString();
        if (!n.matches(channel + "-[a-f0-9]{32}\\.in")
            || !Files.isRegularFile(p, LinkOption.NOFOLLOW_LINKS))
          continue;
        Path processing = dir.resolve(n + ".work");
        Path reply = dir.resolve(n + ".out");
        Files.move(p, processing, StandardCopyOption.ATOMIC_MOVE);
        try {
          check(Files.size(processing) <= 8000000, "Request too large");
          var body = JsonParser.parseString(Files.readString(processing)).getAsJsonObject();
          new Mailbox.Task(body,reply).validate();
          return new Task(reply, body);
        } catch (Exception e) {
          new Task(reply, null).finish(err(e));
        } finally {
          Files.deleteIfExists(processing);
        }
      }
    } catch (IOException e) {
      e.printStackTrace();
    }
    return null;
  }
  public void onInitialize() {
    net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents.SERVER_STOPPED.register(server -> selections.clear());
    net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback.EVENT.register((dispatcher,registries,env) -> {
      var root=net.minecraft.commands.Commands.literal("bbb").requires(src -> src.hasPermission(2));
      for (String k : List.of("pos1","pos2"))
        root.then(net.minecraft.commands.Commands.literal(k).executes(ctx -> mark(ctx.getSource(),k,"")));
      root.then(net.minecraft.commands.Commands.literal("terreno").then(net.minecraft.commands.Commands.literal("salvar")
        .then(net.minecraft.commands.Commands.argument("name",com.mojang.brigadier.arguments.StringArgumentType.word())
        .executes(ctx -> mark(ctx.getSource(),"save",ctx.getArgument("name",String.class))))));
      dispatcher.register(root);
    });
    ServerTickEvents.END_SERVER_TICK.register(s -> {
      if (s.isDedicatedServer()
              ? (!System.getProperties().containsKey("bbb.dir") || !Files.isRegularFile(policy))
              : !local)
        return;
      if (!s.isDedicatedServer() && !s.getWorldData().getLevelName().equals("BBB-Studio"))
        return;
      Task job = take("world");
      if (job == null)
        return;
      try {
        job.finish(run(s, job.body()));
      } catch (Exception e) {
        job.finish(err(e));
      }
    });
  }
  static JsonObject permissions(MinecraftServer s, String dim) throws Exception {
    if (!s.isDedicatedServer()) {
      JsonObject studio = new JsonObject();
      studio.addProperty("server","studio");
      var region = new JsonObject();
      region.addProperty("dimension",dim);
      region.addProperty("mode","auto");
      region.add("min",gson.toJsonTree(new int[]{-512,-62,-512}));
      region.add("max",gson.toJsonTree(new int[]{512,310,512}));
      studio.add("regions",gson.toJsonTree(List.of(region)));
      return studio;
    }
    JsonObject pol = JsonParser.parseString(Files.readString(policy)).getAsJsonObject();
    JsonArray scoped = new JsonArray();
    for (var entry : pol.getAsJsonArray("regions")) {
      var region = entry.getAsJsonObject();
      if (!dimension(region).equals(dim)) continue;
      var lo = region.getAsJsonArray("min");
      var hi = region.getAsJsonArray("max");
      check(lo.size()==3 && hi.size()==3, "Invalid region coordinates");
      pos(lo);
      pos(hi);
      for(int i=0;i<3;i++) check(lo.get(i).getAsInt()<=hi.get(i).getAsInt(), "Inverted region");
      scoped.add(region);
    }
    check(!scoped.isEmpty(), "Dimension not authorized");
    pol.add("regions",scoped);
    return pol;
  }
  // Validate and decode once per RPC, outside the per-block neighbour loop.
  record Region(BlockPos lo, BlockPos hi, String mode) {
    boolean contains(BlockPos p) {
      return p.getX() >= lo.getX() && p.getX() <= hi.getX()
          && p.getY() >= lo.getY() && p.getY() <= hi.getY()
          && p.getZ() >= lo.getZ() && p.getZ() <= hi.getZ();
    }
  }
  static List<Region> regions(JsonObject pol) {
    var result = new ArrayList<Region>();
    for (var item : pol.getAsJsonArray("regions")) {
      var r = item.getAsJsonObject();
      result.add(new Region(pos(r.getAsJsonArray("min")), pos(r.getAsJsonArray("max")),
          str(r, "mode")));
    }
    return result;
  }
  static String mode(List<Region> regions, BlockPos p) {
    String result = "deny";
    for (var r : regions) {
      if (!r.contains(p)) continue;
      switch (r.mode()) {
        case "inspect" -> result = "inspect";
        case "review" -> { if (!result.equals("inspect")) result = "review"; }
        case "auto" -> { if (result.equals("deny")) result = "auto"; }
        default -> { return "deny"; }
      }
    }
    return result;
  }
  static boolean allowedExternal(BlockState state, JsonObject pol) {
    if (state.isAir())
      return true;
    return !state.hasBlockEntity() && state.getFluidState().isEmpty() && pol.has("allowBlocks")
        && pol.getAsJsonArray("allowBlocks")
               .contains(new JsonPrimitive(BlockStateParser.serialize(state).split("\\[")[0]));
  }
  static Object run(MinecraftServer s, JsonObject q) throws Exception {
    boolean dev = !s.isDedicatedServer();
    String dim = dimension(q);
    ServerLevel w = level(s, dim);
    String op = str(q, "op");
    JsonObject pol = permissions(s, dim);
    String id = str(pol, "server");
    check(!id.isBlank() && !id.contains("\n") && !id.contains("\r"), "Invalid server id");
    if (op.equals("cap"))
      return Map.of("server", id, "mode", dev ? "studio" : "fabric", "dimension",
          dim, "scopedBatch", true, "regions", pol.get("regions"), "maxBatch", 2048, "version",
          "1.21.1","protocol",2,"dataVersion",3955,"mspt",s.getAverageTickTimeNanos()/1e6);
    check(id.equals(str(q, "server")), "Server changed");
    if(op.equals("selection"))return selections(dim).get(str(q,"selection"));
    if(op.equals("catalog")){
      var keys=net.minecraft.core.registries.BuiltInRegistries.BLOCK.keySet().stream().map(Object::toString).sorted().toList();
      return Map.of("blocks",keys,"allowed",dev || !pol.has("allowBlocks") ? new JsonArray() : pol.get("allowBlocks"));
    }
    if(op.equals("states")){
      var result=new ArrayList<String>();
      check(q.getAsJsonArray("states").size()<=1024,"Too many states");
      for(var raw:q.getAsJsonArray("states"))try{
        var state=BlockStateParser.parseForBlock(w.registryAccess().lookupOrThrow(Registries.BLOCK),raw.getAsString(),false).blockState();
        result.add(BlockStateParser.serialize(state));
      }catch(Exception invalid){result.add("");}
      return Map.of("states",result);
    }
    var limits = regions(pol);
    if (dev && op.equals("pose")) {
      var player = s.getPlayerList().getPlayers().getFirst();
      var v = q.getAsJsonArray("at");
      check(v.size()==3,"Expected three coordinates");
      for (var coord:v) check(coord.getAsJsonPrimitive().isNumber() &&
          Double.isFinite(coord.getAsDouble()), "Invalid pose");
      var here = BlockPos.containing(v.get(0).getAsDouble(), v.get(1).getAsDouble(), v.get(2).getAsDouble());
      check(!w.isOutsideBuildHeight(here) && w.getWorldBorder().isWithinBounds(here)
          && mode(limits,here).equals("auto"), "Pose out of bounds");
      player.setGameMode(q.get("walk").getAsBoolean() ? GameType.ADVENTURE : GameType.SPECTATOR);
      w.setDayTime(q.has("time") ? q.get("time").getAsLong() : 3200);
      w.setWeatherParameters(6000, 0, false, false);
      player.teleportTo(w, v.get(0).getAsDouble(), v.get(1).getAsDouble(), v.get(2).getAsDouble(),
          q.get("yaw").getAsFloat(), q.get("pitch").getAsFloat());
      return Map.of("pose", true);
    }
    boolean write = op.equals("apply") || op.equals("check");
    check(write || op.equals("read"), "Invalid operation");
    JsonArray rows = q.getAsJsonArray("rows");
    check(rows.size() <= 2048, "Batch too large");
    var result = new ArrayList<String>();
    var edits = new LinkedHashMap<BlockPos, BlockState>();
    String key = write ? str(q, "approval") : "";
    boolean approval = false;
    for (var e : rows) {
      var a = e.getAsJsonArray();
      check(a.size() == (write ? 5 : 3), "Invalid row width");
      var p = pos(a);
      String m = mode(limits, p);
      check(!m.equals("deny") && !w.isOutsideBuildHeight(p) && w.getWorldBorder().isWithinBounds(p),
          "Region denied " + p);
      check(dev || w.hasChunkAt(p), "Unloaded " + p);
      var current = w.getBlockState(p);
      String old = BlockStateParser.serialize(current);
      check(!current.hasBlockEntity() || dev, "Protected block entity " + p);
      if (write) {
        check(!m.equals("inspect"), "Read-only boundary " + p);
        check(old.equals(a.get(3).getAsString()), "Concurrent edit " + p);
        var target = BlockStateParser
                         .parseForBlock(w.registryAccess().lookupOrThrow(Registries.BLOCK),
                             a.get(4).getAsString(), false)
                         .blockState();
        if (!dev) {
          check(allowedExternal(current, pol) && allowedExternal(target, pol),
              "Block outside allowlist");
          for (var d : net.minecraft.core.Direction.values()) {
            var near = p.relative(d);
            String n = mode(limits, near);
            check(!n.equals("deny") && !w.isOutsideBuildHeight(near)
                    && w.getWorldBorder().isWithinBounds(near) && w.hasChunkAt(near)
                    && allowedExternal(w.getBlockState(near), pol),
                "Unsafe boundary " + p);
            if (n.equals("review"))
              approval = true;
          }
        }
        if (m.equals("review"))
          approval = true;
        check(edits.put(p, target) == null, "Duplicate position");
        result.add(BlockStateParser.serialize(target));
      } else
        result.add(old);
    }
    if (write) {
      var digest = java.security.MessageDigest.getInstance("SHA-256");
      digest.update(("bbb-dim-v1\n"+id+"\n"+dim+"\n").getBytes(java.nio.charset.StandardCharsets.UTF_8));
      for (var el : rows)
        for (var val : el.getAsJsonArray())
          digest.update(
              (val.getAsString() + "\n").getBytes(java.nio.charset.StandardCharsets.UTF_8));
      String hash = HexFormat.of().formatHex(digest.digest());
      check(hash.equals(key), "Stale batch or dimension mismatch");
      if (approval) check(pol.has("approved")
              && pol.getAsJsonArray("approved").contains(new JsonPrimitive(hash)),
          "Review required " + hash);
    }
    if (op.equals("check"))
      return Map.of("states", result);
    if (!dev && write) {
      Files.writeString(Path.of("config", "bigbangbuilder-history.jsonl"), gson.toJson(q) + "\n",
          StandardOpenOption.CREATE, StandardOpenOption.APPEND);
    }
    for (var pair : edits.entrySet()) {
      var p = pair.getKey();
      w.setBlock(p, pair.getValue(), 2 | 16);
      check(w.getBlockState(p).equals(pair.getValue()), "Write not confirmed " + p);
    }
    return Map.of("states", result);
  }
}
