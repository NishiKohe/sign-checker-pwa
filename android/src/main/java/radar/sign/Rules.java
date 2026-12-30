package radar.sign;
import java.text.Normalizer;
import java.util.Locale;
final class Rules {
 static final String X="com.twitter.android", Y="jp.co.yahoo.android.ybuzzdetection";
 static String norm(String s){return Normalizer.normalize(s,Normalizer.Form.NFKC).toLowerCase(Locale.ROOT).replaceAll("\\s+","");}
 static boolean hit(String t,String terms){
  for(String w:terms.split("[,、，\\n]")) if(!norm(w).isEmpty() && t.contains(norm(w))) return true;
  return false;
 }
 static int last(String text, String words){
  int index=-1;
  for(String word:words.split(",")) index=Math.max(index,text.lastIndexOf(word));
  return index;
 }
 static String rank(String input,String include,String exclude){
  String t=norm(input);
  if(hit(t,exclude)) return "";
  boolean custom=hit(t,include);
  if(!custom&&!hit(t,"サイン会,サイン本,直筆,為書き,在廊,色紙,スケブ,サイン対応,原画展,個展,単行本持って,サイン入り,サイン販売,サイン券,サインをお入れ,サインします,サインいたします,サインOK,サイン可,サインをします,スケッチブック受付")) return "";
  int closed=last(t,"受付終了,中止,配布終了,募集終了,販売終了,完売,売り切れ,売切,定員に達,満席,予定枚数終了,締め切りました");
  int reopened=last(t,"再入荷,受付再開,販売再開,追加枠,追加募集,キャンセル分,追加配布");
  if(closed>reopened) return "C";
  if(hit(t,"再入荷なし,再入荷の予定は,先着では,先着順では,先着順じゃ,整理券不要,サイン対応なし,サイン不可,追加枠なし,追加募集なし,在廊しません,キャンセル分なし")) return "B";
  if(reopened>=0 || hit(t,"先着,当日券,整理券,本日在廊,本日も在廊,本日は在廊,本日から在廊,販売開始,今から在廊,ただいま在廊")) return "SS";
  if(custom||hit(t,"直筆,為書き,サイン会,サイン対応")) return "S";
  return hit(t,"在廊,サイン本,色紙")?"A":"B";
 }
 static boolean duplicate(String a,String b,long elapsed){
  return elapsed>=0 && elapsed<1800000 && norm(a).equals(norm(b));
 }
}
