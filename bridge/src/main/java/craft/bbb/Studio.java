package craft.bbb;
import static craft.bbb.Bridge.*;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.*;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

public class Studio implements ClientModInitializer {
  boolean started = false;
  Task active;
  int tick = 0, index = 0;
  ArrayList<double[]> trail = new ArrayList<>();
  public void onInitializeClient() {
    if (local || Boolean.getBoolean("bbb.observe"))
      ClientTickEvents.END_CLIENT_TICK.register(this::step);
  }
  void done(Minecraft m, Object data) {
    if (local) {
      m.options.keyUp.setDown(false);
      m.options.keyJump.setDown(false);
    }
    active.finish(data);
    active = null;
  }
  void step(Minecraft m) {
    if (local) {
      m.options.pauseOnLostFocus = false;
      if (!started && m.screen instanceof TitleScreen && m.getOverlay() == null) {
        started = true;
        if (Files.exists(Path.of("saves", "BBB-Studio", "level.dat")))
          m.createWorldOpenFlows().openWorld("BBB-Studio", () -> {});
        else
          m.createWorldOpenFlows().createFreshLevel("BBB-Studio",
              new LevelSettings("BBB-Studio", GameType.CREATIVE, false, Difficulty.PEACEFUL, true,
                  new GameRules(), WorldDataConfiguration.DEFAULT),
              new WorldOptions(42L, false, false),
              r
              -> r.registryOrThrow(Registries.WORLD_PRESET)
                  .getHolderOrThrow(WorldPresets.FLAT)
                  .value()
                  .createWorldDimensions(),
              m.screen);
      }
    }
    if (m.player == null || m.level == null)
      return;
    if (local
        && (!m.hasSingleplayerServer()
            || !m.getSingleplayerServer().getWorldData().getLevelName().equals("BBB-Studio")))
      return;
    if (!local && (m.getCurrentServer()==null || !m.getCurrentServer().ip.matches("(127\\.0\\.0\\.1|localhost)(:[0-9]+)?")))return;
    if (active == null) {
      active = take("client");
      tick = 0;
      index = 0;
      trail.clear();
    }
    if (active == null)
      return;
    try {
      var q = active.body();
      check(q.get("until").getAsLong() > System.currentTimeMillis(), "Timed out");
      String op = str(q, "op");
      var p = m.player;
      tick++;
      if (op.equals("cap")) {
        done(m,
            Map.of("server",
                local                              ? "studio"
                    : m.getCurrentServer() == null ? "local"
                                                   : m.getCurrentServer().ip,
                "mode", local ? "studio" : "observe", "dimension",
                m.level.dimension().location().toString(), "position",
                new double[] {p.getX(), p.getY(), p.getZ()}));
        return;
      }
      if (!local) {
        check(m.getCurrentServer() != null && m.getCurrentServer().ip.equals(str(q, "server")),
            "Server changed");
        check(m.level.dimension().location().toString().equals(str(q, "dimension")),
            "Dimension changed");
      }
      if (op.equals("read")) {
        var vals = new ArrayList<String>();
        var a = q.getAsJsonArray("rows");
        check(a.size() <= 2048, "Batch too large");
        for (var e : a) {
          var at = pos(e.getAsJsonArray());
          check(m.level.hasChunkAt(at), "Unloaded");
          vals.add(BlockStateParser.serialize(m.level.getBlockState(at)));
        }
        done(m, Map.of("states", vals));
        return;
      }
      if (op.equals("capture")) {
        if (local)
          m.options.hideGui = true;
        if (tick < 30 || m.screen != null || m.getOverlay() != null)
          return;
        var path = dir.resolve(UUID.randomUUID() + ".png");
        try (var shot = Screenshot.takeScreenshot(m.getMainRenderTarget())) {
          shot.writeToFile(path);
        }
        done(m,
            Map.of("image", path.getFileName().toString(), "at",
                new double[] {p.getX(), p.getY(), p.getZ()}));
        return;
      }
      check(local, "Read-only observer");
      if (op.equals("we")) {
        check(net.fabricmc.loader.api.FabricLoader.getInstance().isModLoaded("worldedit"),
            "Install WorldEdit in Studio");
        String name = str(q, "name");
        check(name.matches("bbb_[a-f0-9]{32}"), "Invalid export name");
        int angle = q.get("angle").getAsInt();
        check(angle % 90 == 0 && angle >= 0 && angle < 360, "Invalid angle");
        if (tick == 5)
          p.connection.sendCommand("/schem load " + name);
        if (tick == 25 && angle != 0)
          p.connection.sendCommand("/rotate " + angle);
        if (tick == 35)
          p.connection.sendCommand("/paste");
        if (tick >= 60)
          done(m, Map.of("submitted", true));
        return;
      }
      if (op.equals("stop")) {
        done(m, Map.of("stopping", true));
        m.stop();
        return;
      }
      check(op.equals("walk"), "Unknown client operation");
      if (tick < 12)
        return;
      var points = q.getAsJsonArray("points");
      if (tick % 5 == 0)
        trail.add(new double[] {p.getX(), p.getY(), p.getZ()});
      if (index >= points.size() || tick > q.get("ticks").getAsInt()) {
        done(m, Map.of("reached", index, "passed", index == points.size(), "trail", trail));
        return;
      }
      check(!p.getAbilities().flying && !p.isSpectator(), "No flight");
      var a = points.get(index).getAsJsonArray();
      double dx = a.get(0).getAsDouble() - p.getX(), dz = a.get(2).getAsDouble() - p.getZ(),
             dy = a.get(1).getAsDouble() - p.getY();
      if (Math.hypot(dx, dz) < 0.32 && Math.abs(dy) < 0.45) {
        index++;
        m.options.keyUp.setDown(false);
        m.options.keyJump.setDown(false);
        return;
      }
      p.setYRot((float) Math.toDegrees(Math.atan2(-dx, dz)));
      p.setXRot(0);
      m.options.keyUp.setDown(true);
      m.options.keyJump.setDown(dy > 0.62 && p.onGround());
    } catch (Exception e) {
      done(m, err(e));
    }
  }
}
