package radar.sign;
import static org.junit.Assert.*;
import org.junit.Test;
public class SearchTest {
 @Test public void presets(){
  assertEquals(20,Search.queries(Search.DEFAULTS).size());
  assertEquals(2,Search.queries(" a\na\n\nb").size());
  assertTrue(Search.matches("秋葉原　Ｓ","s 書泉 秋葉原"));
  assertFalse(Search.matches("秋葉原 色紙","秋葉原"));
 }
 @Test public void query(){
  assertEquals("https://x.com/search?f=live&q=A%20%26%20B",Search.url("A & B",true));
  assertTrue(Search.url("色紙 #",false).endsWith("%E8%89%B2%E7%B4%99%20%23"));
 }
 @Test public void age(){
  assertFalse(Search.stale("1970-01-01T00:00:00+00:00",5400000));
  assertTrue(Search.stale("1970-01-01T00:00:00+00:00",5400001));
  assertTrue(Search.stale("",0));
 }
}
