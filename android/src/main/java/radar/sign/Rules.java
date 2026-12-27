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
 static String rank(String input,String include,String exclude){
  String t=norm(input);
  if(hit(t,exclude)) return "";
  boolean custom=hit(t,include);
  if(!custom&&!hit(t,"サイン会,サイン本,直筆,為書き,在廊,色紙,スケブ,サイン対応,原画展,個展,単行本持って")) return "";
  if(hit(t,"受付終了,中止,配布終了,募集終了,完売,売り切れ")&&!hit(t,"再入荷,受付再開,販売再開,追加枠")) return "C";
  if(hit(t,"先着,キャンセル分,追加枠,再入荷,販売再開,受付再開,当日券,整理券,本日在廊,販売開始")) return "SS";
  if(custom||hit(t,"直筆,為書き,サイン会,サイン対応")) return "S";
  return hit(t,"在廊,サイン本,色紙")?"A":"B";
 }
 static boolean duplicate(String a,String b,long elapsed){
  return elapsed>=0 && elapsed<1800000 && norm(a).equals(norm(b));
 }
}
