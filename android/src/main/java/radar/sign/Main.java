package radar.sign;
import android.app.*;
import android.os.*;
import android.widget.*;
import android.content.*;
import android.graphics.*;
import android.provider.Settings;
import android.view.*;
import org.json.*;
import java.text.SimpleDateFormat;
import java.util.*;

public class Main extends Activity {
 LinearLayout page,history;
 TextView status;
 SharedPreferences p;
 int ink=0xff142d3a,green=0xff00685f;
 int dp(int v){return (int)(getResources().getDisplayMetrics().density*v);}
 TextView label(String s,int size,int color){
  TextView v=new TextView(this);v.setText(s);v.setTextColor(color);v.setTextSize(size);v.setPadding(0,dp(9),0,dp(5));page.addView(v);return v;
 }
 void button(String s,Runnable action){
  Button v=new Button(this);v.setText(s);v.setTextColor(green);v.setAllCaps(false);v.setOnClickListener(b->action.run());page.addView(v);
 }
 void toggle(String key,String name){
  Switch v=new Switch(this);v.setText(name);v.setTextSize(17);v.setTextColor(ink);v.setMinHeight(dp(50));v.setChecked(p.getBoolean(key,false));
  v.setOnCheckedChangeListener((b,on)->p.edit().putBoolean(key,on).apply());page.addView(v);
 }
 EditText field(String key,String hint){
  EditText v=new EditText(this);v.setHint(hint);v.setText(p.getString(key,""));v.setMinHeight(dp(50));page.addView(v);return v;
 }
 public void onCreate(Bundle b){
  super.onCreate(b);p=Listener.prefs(this);Listener.channels(this);
  ScrollView scroll=new ScrollView(this);scroll.setBackgroundColor(0xfff3f7f6);
  scroll.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(0,i.getSystemWindowInsetTop(),0,i.getSystemWindowInsetBottom());return i;});
  page=new LinearLayout(this);page.setOrientation(1);page.setPadding(dp(20),dp(18),dp(20),dp(36));scroll.addView(page);setContentView(scroll);
  label("SIGN CHECKER    /    02",14,green).setTypeface(Typeface.DEFAULT_BOLD);
  button("エゴサ・保存検索",()->startActivity(new Intent(this,Explore.class)));
  button("Web版の新着を見る",()->startActivity(new Intent(this,Explore.class).putExtra("web",true)));
  label("速報の設定",28,ink).setTypeface(Typeface.DEFAULT_BOLD);
  status=label("",15,green);
  label("選んだアプリから届いた通知だけを判定。Androidの通知アクセス権は他アプリにも及びます。該当した本文は端末内に最大100件保存。DMなどが混ざる可能性があります。",14,ink);
  toggle(Rules.X,"X");toggle(Rules.Y,"Yahoo!リアルタイム検索");
  button("① 通知へのアクセスを許可",()->startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)));
  button("② 再通知を許可",()->{if(Build.VERSION.SDK_INT>=33&&!getSystemService(NotificationManager.class).areNotificationsEnabled())requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},1);else startActivity(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE,getPackageName()));});
  label("SS は緊急通知。A・B・C は履歴のみ。",15,ink);
  toggle("alsoS","S も通知する");
  button("緊急通知の音・振動を設定",()->startActivity(new Intent(Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE,getPackageName()).putExtra(Settings.EXTRA_CHANNEL_ID,Listener.CHANNEL)));
  button("SS テスト通知を送る",()->Listener.alert(this,"SS","動作テスト","架空のサイン会 • 先着受付開始",null));
  label("キーワード",21,ink).setTypeface(Typeface.DEFAULT_BOLD);
  label("サイン会・直筆・在廊などは登録済み。追加語は読点区切り。除外語を優先します。",14,ink);
  EditText plus=field("plus","追加語　例：作家名、再販"),minus=field("minus","除外語　例：譲渡、交換希望");
  button("キーワードを保存",()->{p.edit().putString("plus",plus.getText().toString()).putString("minus",minus.getText().toString()).apply();Toast.makeText(this,"保存しました",Toast.LENGTH_SHORT).show();});
  label("受信履歴",21,ink).setTypeface(Typeface.DEFAULT_BOLD);
  button("更新",this::refresh);
  button("履歴を消去",()->new AlertDialog.Builder(this).setMessage("履歴をすべて消去しますか？").setNegativeButton("戻る",null).setPositiveButton("消去",(d,i)->{p.edit().remove("history").apply();refresh();}).show());
  history=new LinearLayout(this);history.setOrientation(1);page.addView(history);
 }
 protected void onResume(){super.onResume();refresh();}
 void refresh(){
  NotificationManager m=getSystemService(NotificationManager.class);
  boolean allowed=m.isNotificationListenerAccessGranted(new ComponentName(this,Listener.class));
  status.setText("受信 "+(allowed?(p.getBoolean("connected",false)?"接続済":"接続待ち"):"未許可")+"   /   再通知 "+(m.areNotificationsEnabled()&&m.getNotificationChannel(Listener.CHANNEL).getImportance()>0?"有効":"停止中"));
  history.removeAllViews();
  try{
   JSONArray a=new JSONArray(p.getString("history","[]"));
   for(int i=0;i<a.length();i++){
    JSONObject o=a.getJSONObject(i);TextView v=new TextView(this);
    v.setTextColor(ink);v.setTextSize(16);v.setTextIsSelectable(true);v.setPadding(0,dp(12),0,dp(12));
    v.setText(o.getString("rank")+"  /  "+o.getString("from")+"   "+new SimpleDateFormat("MM/dd HH:mm",Locale.JAPAN).format(new Date(o.getLong("time")))+"\n"+o.getString("text"));history.addView(v);
   }
  }catch(JSONException ignored){}
 }
}
