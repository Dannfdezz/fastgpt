using System;
using System.IO;
using System.Drawing;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Diagnostics;
using System.Text.RegularExpressions;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;
class Aurora:Form{
 [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h,int a,ref int v,int size);
 WebView2 web=new WebView2();
 Uri uri;
 static string home=AppDomain.CurrentDomain.BaseDirectory;
 static string log=Path.Combine(home,"ventana.log");
 static void Shortcut(){
  string target=File.ReadAllText(Path.Combine(home,"launcher.txt"),System.Text.Encoding.Unicode).TrimEnd('\0');
  if(!File.Exists(target))return;
  dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
  string path=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"FastGPT.lnk");
  dynamic link=shell.CreateShortcut(path);
  link.TargetPath=target;link.WorkingDirectory=Path.GetDirectoryName(target);
  link.IconLocation=Path.Combine(home,"FastGPT.ico")+",0";link.Description="FastGPT Aurora";link.Save();
 }
 public Aurora(Uri url){
  uri=url; Text="FastGPT Aurora"; BackColor=Color.FromArgb(16,16,20);
  Icon=new Icon(Path.Combine(home,"FastGPT.ico")); StartPosition=FormStartPosition.CenterScreen;
  MinimumSize=new Size(850,560);Size=new Size(Math.Min(1390,Screen.PrimaryScreen.WorkingArea.Width),Math.Min(900,Screen.PrimaryScreen.WorkingArea.Height));
  web.Dock=DockStyle.Fill;web.DefaultBackgroundColor=BackColor;Controls.Add(web);
 }
 protected override async void OnShown(EventArgs e){
  base.OnShown(e);
  try { int dark=1; if(DwmSetWindowAttribute(Handle,20,ref dark,4)!=0)DwmSetWindowAttribute(Handle,19,ref dark,4); } catch { }
  try{Shortcut();}catch(Exception x){File.AppendAllText(log,x.ToString());Text+=" · Error de acceso directo";}
  try{
   var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(home,"WebView"));
   await web.EnsureCoreWebView2Async(env);
   web.CoreWebView2.WebMessageReceived+=(sender,args)=>{
    string message=args.TryGetWebMessageAsString();
    var m=Regex.Match(message,@"https://github\.com/Dannfdezz/fastgpt/releases/tag/[A-Za-z0-9._-]+",RegexOptions.CultureInvariant);
    if(m.Success)Process.Start(new ProcessStartInfo(m.Value){UseShellExecute=true});
   };
   web.CoreWebView2.Settings.IsStatusBarEnabled=false;
   web.CoreWebView2.Settings.AreBrowserAcceleratorKeysEnabled=false;
   web.CoreWebView2.NewWindowRequested+=(s,a)=>a.Handled=true;
   web.CoreWebView2.NavigationStarting+=(s,a)=>{if(a.Uri!=uri.AbsoluteUri)a.Cancel=true;};
   web.CoreWebView2.ProcessFailed+=(s,a)=>{if(a.ProcessFailedKind==CoreWebView2ProcessFailedKind.RenderProcessExited)web.Reload();};
   web.Source=uri;
  }catch(Exception x){File.AppendAllText(log,x.ToString());MessageBox.Show("No se pudo abrir la ventana. Comprueba Microsoft Edge WebView2 Runtime y ventana.log.\n"+x.Message,"FastGPT");Environment.Exit(2);}
 }
 [STAThread] static int Main(string[] args){
  try{
   if(args.Length!=1)return 1;
   var address=new Uri(args[0]);if(address.Host!="127.0.0.1"||address.Scheme!="http")return 1;
   Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);Application.Run(new Aurora(address));return 0;
  }catch(Exception x){File.AppendAllText(log,x.ToString());MessageBox.Show(x.Message,"FastGPT");return 2;}
 }
}
