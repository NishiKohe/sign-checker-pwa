package radar.sign;
import java.util.*;
import java.net.URLEncoder;
import java.time.*;

final class Search {
 static final String DEFAULTS=String.join("\n","サイン会 先着","サイン会 追加枠","サイン会 キャンセル分","サイン本 販売開始","サイン本 再入荷","直筆色紙 販売","為書き サイン本","在廊 サイン","本日在廊","サイン対応","単行本 持ってきて","色紙 抽選","原画家 サイン会","メロンブックス サイン本","秋葉原 整理券","池袋 個展","美少女ゲーム 販売終了","買取強化 PCゲーム","プレバン 予約復活","カートン 予約開始");
 static List<String> queries(String raw){
  Set<String> result=new LinkedHashSet<>();
  for(String s:raw.split("\n")) if(!s.trim().isEmpty()) result.add(s.trim());
  return new ArrayList<>(result);
 }
 static String url(String text,boolean x){
  try{
   String q=URLEncoder.encode(text,"UTF-8").replace("+","%20");
   return x?"https://x.com/search?f=live&q="+q:"https://search.yahoo.co.jp/realtime/search?p="+q;
  }catch(java.io.UnsupportedEncodingException e){throw new AssertionError(e);}
 }
 static boolean stale(String stamp,long now){
  try{long age=now-Instant.parse(stamp).toEpochMilli();return age>5400000||age< -300000;}
  catch(Exception e){return true;}
 }
 static boolean matches(String query,String text){
  for(String q:query.trim().split("[\\s　]+")) if(!Rules.norm(text).contains(Rules.norm(q)))return false;
  return true;
 }
}
