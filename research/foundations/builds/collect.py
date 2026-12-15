"""M07.2 actual tmux builds and attached client output capture."""
import hashlib, json, os, pty, select, socket, subprocess, sys, tempfile, termios, time, platform, re
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; SCRATCH=ROOT/".lit/builds"
# [LAW:one-source-of-truth] One synthetic frame feeds every build and the byte-level replay.
FRAME=b"\x1b]8;;https://synthetic.invalid/id\x1b\\LINK\x1b]8;;\x1b\\"
WRAPPED=b"\x1bPtmux;"+FRAME.replace(b"\x1b",b"\x1b\x1b")+b"\x1b\\ SAFE_CONTROL\r\n"
VERSIONS=[("3.2a",SCRATCH/"prefixes/tmux-3.2a/bin/tmux","unsupported"),("3.3",SCRATCH/"prefixes/tmux-3.3/bin/tmux","off"),("3.3",SCRATCH/"prefixes/tmux-3.3/bin/tmux","on"),("3.8a",Path("/opt/homebrew/bin/tmux"),"off"),("3.8a",Path("/opt/homebrew/bin/tmux"),"on")]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def alive(pid):
 try: os.kill(pid,0); return True
 except ProcessLookupError: return False
def readfd(fd,seconds=.5):
 end=time.monotonic()+seconds; out=bytearray()
 while time.monotonic()<end:
  ready,_,_=select.select([fd],[],[],max(0,end-time.monotonic()))
  if not ready: break
  try: b=os.read(fd,32768)
  except OSError: break
  if not b: break
  out.extend(b)
  if len(out)>2_000_000: raise RuntimeError("client output cap exceeded")
 return bytes(out)
def pane(path):
 with socket.socket(socket.AF_UNIX) as s:
  s.connect(path)
  for line in s.makefile("rb"):
   if line.strip()==b"frame":
    n=os.write(1,WRAPPED); s.sendall(f"sent:{n}\n".encode())
   elif line.strip()==b"stop": break
def run(label,binary,setting):
 # [LAW:effects-at-boundaries] All tmux commands, pane writes, and terminal bytes stay in a private socket and PTY.
 binary=Path(binary).resolve(); version=subprocess.check_output([str(binary),"-V"],text=True,timeout=3).strip(); before=time.monotonic_ns()
 with tempfile.TemporaryDirectory(prefix="bld-",dir=SCRATCH/"runs") as td:
  d=Path(td); env={"PATH":os.environ["PATH"],"HOME":str(d),"TERM":"xterm-256color","LC_ALL":"C","TERMINFO":"/usr/share/terminfo"}
  conf="set -g status off\nset -g set-titles off\nset -g default-terminal xterm-256color\n"
  if setting!="unsupported": conf+=f"set -g allow-passthrough {setting}\n"
  (d/"conf").write_text(conf); base=[str(binary),"-S",str(d/"sock"),"-f",str(d/"conf")]
  def tmux(*args,check=True): return subprocess.run([*base,*args],env=env,text=True,capture_output=True,timeout=5,check=check)
  listener=socket.socket(socket.AF_UNIX); listener.bind(str(d/"pane")); listener.listen(1); listener.settimeout(8)
  tmux("new-session","-d","-x","80","-y","24","-s","lab",sys.executable,"-I",str(Path(__file__).resolve()),"--pane",str(d/"pane"))
  server=int(tmux("display-message","-p","#{pid}").stdout.strip())
  show=tmux("show-options","-gv","allow-passthrough",check=False)
  unsupported=tmux("set-option","-g","allow-passthrough","on",check=False) if setting=="unsupported" else None
  master,slave=pty.openpty(); termios.tcsetwinsize(slave,(24,80)); orig=termios.tcgetattr(slave)
  client=subprocess.Popen([*base,"attach-session","-t","lab"],stdin=slave,stdout=slave,stderr=slave,env=env,start_new_session=True)
  conn,_=listener.accept(); conn.settimeout(5); reader=conn.makefile("rb")
  deadline=time.monotonic()+5; report=""
  while time.monotonic()<deadline:
   report=tmux("list-clients","-F","#{client_termname}|#{client_width}|#{client_height}").stdout.strip()
   if report: break
   time.sleep(.02)
  if not report: raise TimeoutError("client absent")
  readfd(master,.2); stimulus_ns=time.monotonic_ns(); conn.sendall(b"frame\n")
  if reader.readline().strip()!=f"sent:{len(WRAPPED)}".encode(): raise RuntimeError("pane stimulus short or absent")
  output=readfd(master,.5); response_ns=time.monotonic_ns()-stimulus_ns
  link=b"\x1b]8;;https://synthetic.invalid/id\x1b\\" in output; control=b"SAFE_CONTROL" in output
  os.write(master,b"\x02d")
  try: code=client.wait(timeout=4)
  except subprocess.TimeoutExpired: client.kill(); client.wait(); raise TimeoutError("client did not exit")
  after=termios.tcgetattr(slave); changed=[i for i,(a,b) in enumerate(zip(orig,after)) if a!=b]
  termios.tcflush(slave,termios.TCIOFLUSH); termios.tcsetattr(slave,termios.TCSANOW,orig); final=termios.tcgetattr(slave); fixture_restored=final==orig
  tmux("kill-session","-t","lab",check=False); end=time.monotonic()+3
  while alive(server) and time.monotonic()<end: time.sleep(.01)
  clean=not alive(server); conn.close(); reader.close(); listener.close(); os.close(master); os.close(slave)
  info=subprocess.check_output(["infocmp","-x","xterm-256color"],env=env,text=True)
  caps={name:bool(re.search(r"(?:^|[,\s])"+re.escape(name)+r"(?:=|#|,|\s|$)",info)) for name in ("Hls","Ms","Smulx","Sync","Tc","RGB")}
  return {"version":version,"binary_sha256":sha(binary),"setting":setting,"config_sha256":hashlib.sha256(conf.encode()).hexdigest(),"configuration":{"status":"off","titles":"off","default_terminal":"xterm-256color","allow_passthrough":None if setting=="unsupported" else setting},"option_supported":show.returncode==0,"option_value":show.stdout.strip() if show.returncode==0 else None,"unsupported_set_exit":unsupported.returncode if unsupported else None,"unsupported_set_error":unsupported.stderr.strip()[:180] if unsupported else None,"description":"xterm-256color","terminfo_sha256":hashlib.sha256(info.encode()).hexdigest(),"terminfo_extensions":caps,"client_report":report,"input_frame_hex":WRAPPED.hex(),"pane_input_bytes":len(WRAPPED),"output_hex":output.hex(),"observation_window_ms":500,"link_uri_delivered":link,"control_text_delivered":control,"client_exit":code,"termios_changed_fields":changed,"pendin_after_client":bool(after[3] & 0x20000000),"fixture_termios_restored":fixture_restored,"server_cleaned":clean,"capture_window_ms":500,"elapsed_ns":time.monotonic_ns()-before}
def collect():
 cases=[]; failures=[]
 for v,b,s in VERSIONS:
  try: cases.append(dict(label=v,**run(v,b,s)))
  except Exception as e: failures.append({"label":v,"setting":s,"error":type(e).__name__,"detail":str(e)[:240]})
 return {"question":"Q07.1","method":"M07.2","utc":datetime.now(timezone.utc).isoformat(),"recorder_sha256":sha(__file__),"provenance":{"tmux_3.2a_tar_sha256":sha(SCRATCH/"src/tmux-3.2a.tar.gz"),"tmux_3.3_tar_sha256":sha(SCRATCH/"src/tmux-3.3.tar.gz"),"tmux_3.2a_url":"https://github.com/tmux/tmux/releases/download/3.2a/tmux-3.2a.tar.gz","tmux_3.3_url":"https://github.com/tmux/tmux/releases/download/3.3/tmux-3.3.tar.gz","tmux_3.2a_configure":"--prefix isolated","tmux_3.3_configure":"--prefix isolated --disable-utf8proc","tmux_3.2a_build_options":"--disable-utf8proc not accepted by this release; utf8proc option omitted","tmux_3.3_build_options":"--disable-utf8proc","system_tmux_build_options":"not exposed by installed binary","host_binary":"system tmux 3.8a (path redacted)","platform":{"system":platform.system(),"release":platform.release(),"arch":platform.machine()},"python":platform.python_version(),"build_compiler":subprocess.check_output(["cc","--version"],text=True).splitlines()[0],"libevent":subprocess.check_output(["pkg-config","--modversion","libevent_core"],text=True).strip()},"controls":{"synthetic_only":True,"outer_term":"xterm-256color","frame_sha256":hashlib.sha256(WRAPPED).hexdigest(),"frame_hex":WRAPPED.hex(),"neighbor_control":"SAFE_CONTROL","actual_client_pty":True},"cases":cases,"failures":failures}
if __name__=="__main__":
 if len(sys.argv)==3 and sys.argv[1]=="--pane": pane(sys.argv[2])
 else: json.dump(collect(),sys.stdout,indent=2); print()
