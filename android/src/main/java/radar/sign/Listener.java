package radar.sign;
import android.app.*;
import android.content.*;
import android.service.notification.*;
import android.os.Bundle;
import org.json.*;

public class Listener extends NotificationListenerService {
 static final String CHANNEL="urgent", NORMAL="important";
 static SharedPreferences prefs(Context c){return c.getSharedPreferences("radar",0);}
 static void channels(Context c){
  NotificationManager m=c.getSystemService(NotificationManager.class);
  NotificationChannel h=new NotificationChannel(CHANNEL,"SS 緊急",4);
  h.enableVibration(true);
  m.createNotificationChannel(h);
  m.createNotificationChannel(new NotificationChannel(NORMAL,"S 重要",3));
 }
 static void alert(Context c,String rank,String from,String text,PendingIntent target){
  NotificationManager m=c.getSystemService(NotificationManager.class);
  if(!m.areNotificationsEnabled()) return;
  channels(c);
  if(target==null) target=PendingIntent.getActivity(c,0,new Intent(c,Main.class),PendingIntent.FLAG_IMMUTABLE);
  Notification n=new Notification.Builder(c,rank.equals("SS")?CHANNEL:NORMAL)
   .setSmallIcon(R.drawable.bell).setContentTitle(rank+"  •  "+from)
   .setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text))
   .setVisibility(Notification.VISIBILITY_PRIVATE).setContentIntent(target).setAutoCancel(true).build();
  m.notify(text.hashCode(),n);
 }
 public void onListenerConnected(){prefs(this).edit().putBoolean("connected",true).apply();}
 public void onListenerDisconnected(){prefs(this).edit().putBoolean("connected",false).apply();}
 public void onNotificationPosted(StatusBarNotification sb){
  String pkg=sb.getPackageName();
  if(!Rules.X.equals(pkg)&&!Rules.Y.equals(pkg)) return;
  SharedPreferences p=prefs(this);
  if(!p.getBoolean(pkg,false)||sb.isOngoing()) return;
  Notification n=sb.getNotification();
  if((n.flags&Notification.FLAG_GROUP_SUMMARY)!=0||Notification.CATEGORY_MESSAGE.equals(n.category)) return;
  Bundle e=n.extras;
  if(e==null)return;
  String text=(e.getCharSequence(Notification.EXTRA_TITLE,"")+" "+e.getCharSequence(Notification.EXTRA_BIG_TEXT,e.getCharSequence(Notification.EXTRA_TEXT,""))).trim();
  if(text.isEmpty()) return;
  if(text.length()>1500) text=text.substring(0,1500);
  String rank=Rules.rank(text,p.getString("plus",""),p.getString("minus",""));
  if(rank.isEmpty())return;
  long now=System.currentTimeMillis();
  String from=pkg.equals(Rules.X)?"X":"Yahoo!";
  try{
   JSONArray old=new JSONArray(p.getString("history","[]")),out=new JSONArray();
   out.put(new JSONObject().put("time",now).put("text",text).put("rank",rank).put("from",from));
   for(int i=0;i<old.length();i++){
    JSONObject row=old.getJSONObject(i);
    long age=now-row.getLong("time");
    if(Rules.duplicate(text,row.getString("text"),age))return;
    if(age<604800000L&&out.length()<100)out.put(row);
   }
   p.edit().putString("history",out.toString()).apply();
  }catch(JSONException ignored){return;}
  if(rank.equals("SS")||rank.equals("S")&&p.getBoolean("alsoS",false))
   alert(this,rank,from,text,n.contentIntent);
 }
}
