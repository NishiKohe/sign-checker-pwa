package radar.sign;
import android.app.*;
import android.os.*;
import android.content.*;
import android.net.Uri;
import android.widget.*;
import android.graphics.Typeface;
import android.view.*;
import java.io.*;
import java.net.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import org.json.*;

public class Explore extends Activity {
 static final String HOME="https://nishikohe.github.io/sign-checker-pwa/";
 LinearLayout page,list;
 TextView info;
 EditText input;
 JSONObject feed;
 boolean recent=true;
 int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 LinearLayout column(){LinearLayout l=new LinearLayout(this);l.setOrientation(1);return l;}
 TextView text(LinearLayout l,String s,int size){
  TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(0xff153849);t.setPadding(0,dp(7),0,dp(7));l.addView(t);return t;
 }
 void action(LinearLayout l,String name,Runnable run){
  Button b=new Button(this);b.setAllCaps(false);b.setText(name);b.setTextColor(0xff00685f);b.setOnClickListener(v->run.run());
  l.addView(b,new LinearLayout.LayoutParams(l.getOrientation()==0?0:-1,-2,1));
 }
 LinearLayout row(LinearLayout l){LinearLayout r=new LinearLayout(this);l.addView(r);return r;}
 void open(String url){
  Uri u=Uri.parse(url);
  if(!"https".equalsIgnoreCase(u.getScheme())||u.getHost()==null||u.getUserInfo()!=null){message("安全なリンクを確認できません");return;}
  try{startActivity(new Intent(Intent.ACTION_VIEW,u));}catch(ActivityNotFoundException e){message("ブラウザが見つかりません");}
 }
 void message(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
 String saved(){return getSharedPreferences("search",0).getString("words",Search.DEFAULTS);}
 void save(String s){getSharedPreferences("search",0).edit().putString("words",String.join("\n",Search.queries(s))).apply();showQueries();}
 void search(boolean x){
  String q=input.getText().toString().trim();
  if(q.isEmpty()){message("検索語を入力してください");return;}
  open(Search.url(q,x));
 }
 void showQueries(){
  list.removeAllViews();
  for(String s:Search.queries(saved())){
   LinearLayout r=row(list);
   Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
   b.setOnClickListener(v->{input.setText(s);((ScrollView)page.getParent()).smoothScrollTo(0,0);});
   r.addView(b,new LinearLayout.LayoutParams(0,-2,1));
   for(boolean x:new boolean[]{true,false}){
    Button link=new Button(this);link.setMinWidth(0);link.setMinimumWidth(0);link.setText(x?"X":"Yahoo!");link.setAllCaps(false);
    link.setOnClickListener(v->open(Search.url(s,x)));r.addView(link,new LinearLayout.LayoutParams(dp(x?50:76),-2));
   }
  }
 }
 void setupSearch(){
  LinearLayout r=row(page);
  action(r,"X 最新",()->search(true));action(r,"Yahoo!",()->search(false));
  r=row(page);
  action(r,"先頭に保存",()->{if(input.length()>0)save(input.getText()+"\n"+saved());});
  action(r,"一覧を編集",()->{
   EditText e=new EditText(this);e.setText(saved());e.setMaxLines(9);
   new AlertDialog.Builder(this).setTitle("1行に1条件 • 削除と並べ替え").setView(e)
    .setPositiveButton("保存",(d,i)->save(e.getText().toString())).setNegativeButton("戻る",null).show();
  });
  text(page,"検索ボタンで指定先に検索語を送ります。自動巡回は行いません。Yahoo!の新着通知は公式アプリで別途登録してください。",14);
  page.addView(list);showQueries();
 }
 boolean loading, failed;
 int failures(JSONObject group){
  JSONObject checks=group==null?null:group.optJSONObject("checks");
  if(checks==null)return 0;
  int errors=0;
  java.util.Iterator<String> keys=checks.keys();
  while(keys.hasNext()){
   JSONObject check=checks.optJSONObject(keys.next());
   if(check!=null&&check.has("error"))errors++;
  }
  return errors;
 }
 String coverage(){
  JSONObject health=feed.optJSONObject("collection_health");
  JSONObject review=health==null?null:health.optJSONObject("needs_review");
  JSONObject groups=feed.optJSONObject("publisher_watch");
  if(review==null||groups==null||!feed.has("wani_watch"))return "取得状況を確認できません";
  java.util.ArrayList<String> warnings=new java.util.ArrayList<>();
  java.util.Iterator<String> names=review.keys();
  while(names.hasNext()){
   String name=names.next();
   warnings.add(name.replace("melonbooks","メロンブックス").replace("animate","アニメイト").replace("gamers","ゲーマーズ"));
  }
  int errors=failures(feed.optJSONObject("wani_watch"));
  names=groups.keys();
  while(names.hasNext())errors+=failures(groups.optJSONObject(names.next()));
  if(errors>0)warnings.add("出版社 "+errors+"経路");
  return warnings.isEmpty()?"":"取得要確認　"+android.text.TextUtils.join("、",warnings);
 }
 void display(){
  if(feed==null)return;
  list.removeAllViews();
  JSONArray items=feed.optJSONArray("items");
  String stamp=feed.optString("generated_at");
  boolean stale=Search.stale(stamp,System.currentTimeMillis());
  try{stamp=Instant.parse(stamp).atZone(ZoneId.of("Asia/Tokyo")).format(DateTimeFormatter.ofPattern("MM/dd HH:mm"));}catch(Exception ignored){}
  int count=0;
  for(int i=0;i<items.length();i++){
   JSONObject o=items.optJSONObject(i);
   if(o==null||recent&&!o.optString("tags").contains("新着"))continue;
   String title=o.optString("title"),source=o.optString("source"),url=o.optString("url");
   if(!Search.matches(input.getText().toString(),title+" "+source+" "+o.optString("creator")+" "+o.optString("location")))continue;
   count++;
   LinearLayout card=column();card.setPadding(dp(12),dp(6),dp(12),dp(10));card.setBackgroundColor(0xffffffff);
   LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(10);list.addView(card,lp);
   text(card,source+"   •   "+o.optString("method").replace("first_come","先着").replace("lottery","抽選"),13).setTextColor(0xff00776b);
   text(card,title,17).setTypeface(Typeface.DEFAULT_BOLD);
   if(!o.isNull("apply_end"))text(card,"締切候補  "+o.optString("apply_end"),13);
   action(card,"掲載元を開く  ↗",()->open(url));
  }
  info.setText((stale?"更新遅延・日時要確認  ":"")+"収集 "+stamp+" JST  /  "+count+"件\n新着はWeb版の判定。残枠・締切は掲載元で確認してください。");
  String warning=coverage();
  if(!warning.isEmpty())info.append("\n"+warning);
  if(failed)info.append("\n更新失敗。前回の結果を表示中");
  info.setTextColor(stale||failed||!warning.isEmpty()?0xffa44a14:0xff00685f);
 }
 void load(){
  if(loading)return;
  loading=true;
  info.setText("Web版から取得中…");
  new Thread(()->{
   HttpURLConnection c=null;
   try{
    c=(HttpURLConnection)new URL(HOME+"data/items.json").openConnection();
    c.setInstanceFollowRedirects(false);c.setUseCaches(false);c.setConnectTimeout(8000);c.setReadTimeout(12000);
    if(c.getResponseCode()!=200)throw new IOException();
    ByteArrayOutputStream b=new ByteArrayOutputStream();
    try(InputStream in=c.getInputStream()){
     byte[] buf=new byte[8192];int n;
     while((n=in.read(buf))!=-1){if(b.size()+n>5000000)throw new IOException();b.write(buf,0,n);}
    }
    JSONObject data=new JSONObject(b.toString("UTF-8"));
    if(data.getJSONArray("items").length()!=data.getInt("count"))throw new IOException();
    runOnUiThread(()->{if(!isDestroyed()){loading=false;failed=false;feed=data;display();}});
   }catch(Exception e){runOnUiThread(()->{loading=false;failed=true;if(feed==null)info.setText("取得失敗。更新を押して再試行してください。");else display();});}
   finally{if(c!=null)c.disconnect();}
  }).start();
 }
 public void onCreate(Bundle b){
  super.onCreate(b);
  boolean web=getIntent().getBooleanExtra("web",false);
  ScrollView sc=new ScrollView(this);sc.setBackgroundColor(0xfff3f7f6);
  sc.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(0,i.getSystemWindowInsetTop(),0,i.getSystemWindowInsetBottom());return i;});
  page=column();list=column();page.setPadding(dp(16),dp(16),dp(16),dp(30));sc.addView(page);setContentView(sc);
  text(page,web?"Web版の新着":"エゴサ・保存検索",25).setTypeface(Typeface.DEFAULT_BOLD);
  input=new EditText(this);input.setHint(web?"作品・作家・店舗・地域":"検索語を入力");input.setSingleLine(true);page.addView(input);
  if(!web){setupSearch();return;}
  LinearLayout r=row(page);action(r,"新着",()->{recent=true;display();});action(r,"全件",()->{recent=false;display();});action(r,"更新",this::load);
  input.setOnEditorActionListener((v,id,event)->{display();return true;});
  action(page,"Web版を開く  ↗",()->open(HOME));info=text(page,"",14);page.addView(list);load();
 }
}
