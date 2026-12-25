package craft.bbb;

import java.util.*;

/** Ephemeral selection only. Neither naming nor reading corners grants world permissions. */
public final class Selections {
  private final String dimension;
  public Selections() { this("minecraft:overworld"); } // Paper remains Overworld-only.
  public Selections(String dimension) { this.dimension = Objects.requireNonNull(dimension); }
  private final Map<UUID, int[][]> positions = new HashMap<>();
  private final Map<String, int[][]> named = new HashMap<>();

  public String mark(UUID operator, String cmd, String name, int x, int y, int z) {
    var points = positions.computeIfAbsent(operator, id -> new int[2][]);
    if ("pos1".equals(cmd) || "pos2".equals(cmd)) {
      points[cmd.equals("pos1") ? 0 : 1] = new int[]{x,y,z};
      return cmd + " " + x + " " + y + " " + z;
    }
    if (!name.matches("[A-Za-z0-9_-]{1,48}") || points[0]==null || points[1]==null)
      return "Use /bbb pos1, /bbb pos2, /bbb terreno salvar NOME";
    String key = operator + "/" + name;
    named.put(key, points.clone());
    return "BBB selection " + key;
  }
  public Object get(String key) {
    var pair = Objects.requireNonNull(named.get(key), "Unknown selection");
    int[] lo = new int[3], hi = new int[3];
    for (int a=0;a<3;a++) {
      lo[a] = Math.min(pair[0][a],pair[1][a]);
      hi[a] = Math.max(pair[0][a],pair[1][a]);
    }
    return Map.of("selection",key,"low",lo,"high",hi,"dimension",dimension);
  }
  public void clear(){positions.clear(); named.clear();}
}
