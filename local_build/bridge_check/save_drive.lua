-- Run by local_build/bridge_check/save_run.sh. Boots with a save: START/A through title + Continue, then the keys in UBX_PLAN ("start end key" lines, keys A B S U D L R),
-- logs map/pos changes, applymovement (handler 0x0806B200) with movement bytes, heartbeat every 100 frames, screenshots every 300.
local OUT=os.getenv("UBX_OUT"); local MAXF=tonumber(os.getenv("UBX_FRAMES") or "6000")
local log=io.open(OUT.."/run.tsv","w"); local f=0; local last=""
local KEY={A=0,B=1,S=3,R=4,L=5,U=6,D=7}
local plan={}
local pf=os.getenv("UBX_PLAN")
if pf and pf~="" then for line in io.lines(pf) do local a,b,k=line:match("(%d+)%s+(%d+)%s+(%a)") if a then plan[#plan+1]={tonumber(a),tonumber(b),KEY[k]} end end end
local function sb1() return emu:read32(0x03005008) end
local function rd32(a) return emu:read8(a)|(emu:read8(a+1)<<8)|(emu:read8(a+2)<<16)|(emu:read8(a+3)<<24) end
local function state() local s1=sb1(); if s1>=0x02000000 and s1<0x02040000 then
  return string.format("map=%d.%d pos=%d,%d",emu:read8(s1+4),emu:read8(s1+5),emu:read16(s1),emu:read16(s1+2)) end return "map=-" end
emu:setBreakpoint(function()
  local ctx=emu:readRegister("r0"); local sp=rd32(ctx+8); local mv=rd32(sp+2)
  log:write(string.format("%d\tapplymovement\t%s\tcmd=%08x\tid=%d\tmove=%08x\tbytes=%02x %02x\n",f,state(),sp-1,emu:read8(sp),mv,emu:read8(mv),emu:read8(mv+1))); log:flush()
end, 0x0806B200)
callbacks:add("frame", function()
  f=f+1
  local s=state(); if s~=last then log:write(f.."\t"..s.."\n"); log:flush(); last=s end
  if f%100==0 then log:write(string.format("%d\theartbeat\t%s\n",f,s)); log:flush() end
  if f%300==0 then emu:screenshot(string.format("%s/s_%06d.png",OUT,f)) end
  local keys=0
  if f<1400 then if f%60<4 then keys=(f<700) and (1<<3) or 1 end end
  for _,p in ipairs(plan) do if f>=p[1] and f<p[2] then keys=keys|(1<<p[3]) end end
  emu:setKeys(keys)
  if f>=MAXF then log:write(f.."\tEND\n"); log:close(); emu:screenshot(OUT.."/final.png"); os.exit(0) end
end)
