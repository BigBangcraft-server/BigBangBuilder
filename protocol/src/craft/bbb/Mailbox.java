package craft.bbb;

import com.google.gson.*;
import java.io.IOException;
import java.nio.file.*;
import java.util.HexFormat;
import java.security.MessageDigest;
import java.nio.charset.StandardCharsets;

public final class Mailbox {
  public static final int VERSION = 2;
  public static final String BOOT = boot();
  static String boot(){
    try{return Files.readString(Path.of("/proc/sys/kernel/random/boot_id")).strip();}
    catch(IOException e){throw new IllegalStateException("Linux local boot id required",e);}
  }
  private static final Gson JSON = new Gson();
  public static void require(boolean ok,String reason){
    if(!ok) throw new IllegalArgumentException(reason);
  }
  public record Task(JsonObject request, Path target) {
    public void finish(Object answer) {
      try {
        Path tmp=Files.createTempFile(target.getParent(),"answer",".tmp");
        Files.writeString(tmp,JSON.toJson(answer));
        Files.move(tmp,target,StandardCopyOption.ATOMIC_MOVE);
      } catch(IOException e){ throw new java.io.UncheckedIOException(e); }
    }
    public void fail(Exception e){ finish(java.util.Map.of("error", e.toString())); }
    public void validate() {
      require(BOOT.equals(request.get("boot").getAsString()),"Different host");
      require(request.get("protocol").getAsInt()==VERSION,"Unsupported protocol");
      require(request.get("until").getAsLong()>System.currentTimeMillis(),"Expired");
    }
  }
  public static Task poll(Path root,String channel) throws IOException {
    try(var files=Files.newDirectoryStream(root,channel+"-*.in")){
      for(Path p:files){
        String n=p.getFileName().toString();
        if(!n.matches(channel+"-[a-f0-9]{32}\\.in") || !Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)) continue;
        Path work=root.resolve(n+".work"), reply=root.resolve(n+".out");
        Files.move(p,work,StandardCopyOption.ATOMIC_MOVE);
        try{
          require(Files.size(work)<=8000000,"Request too large");
          var task=new Task(JsonParser.parseString(Files.readString(work)).getAsJsonObject(),reply);
          task.validate();
          return task;
        }catch(Exception e){ new Task(null,reply).fail(e); }
        finally{ Files.deleteIfExists(work); }
      }
    }
    return null;
  }
  public static String digest(JsonArray rows) throws Exception{
    var md=MessageDigest.getInstance("SHA-256");
    for(var row:rows)for(var v:row.getAsJsonArray())
      md.update((v.getAsString()+"\n").getBytes(StandardCharsets.UTF_8));
    return HexFormat.of().formatHex(md.digest());
  }
}
