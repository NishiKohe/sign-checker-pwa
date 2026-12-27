package radar.sign;
import org.junit.Test;
import static org.junit.Assert.*;
public class RulesTest {
 @Test public void ranking(){
  assertEquals("SS",Rules.rank("サイン会 先着","",""));
  assertEquals("C",Rules.rank("先着サイン本完売","",""));
  assertEquals("SS",Rules.rank("サイン本完売後の再入荷","",""));
  assertEquals("S",Rules.rank("先生の直筆","",""));
  assertEquals("A",Rules.rank("明日在廊","",""));
  assertEquals("B",Rules.rank("原画展","",""));
  assertEquals("",Rules.rank("サイン会 抽選","","抽選"));
  assertEquals("",Rules.rank("先着","",""));
  assertEquals("S",Rules.rank("ＢＯＯＴＨ","booth",""));
 }
 @Test public void duplicate(){
  assertTrue(Rules.duplicate("X １","X1",1));
  assertFalse(Rules.duplicate("X","X",1800000));
  assertFalse(Rules.duplicate("受付","受付再開",1));
 }
}
