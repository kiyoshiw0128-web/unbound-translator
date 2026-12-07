-- Screenshot driver (throwaway, work/font). Same boot as local_build/bridge_check/drive.lua.
-- env: UBX_OUT dir; UBX_MASH_UNTIL frame (mash A/START like drive.lua until then; RIGHT presses UBX_RIGHTS on char select);
--      UBX_EVENTS "frame:mask,frame:mask,..." (mask held 4 frames; GBA keys A=1 B=2 SEL=4 START=8 RIGHT=16 LEFT=32 UP=64 DOWN=128 R=256 L=512);
--      UBX_SHOTS "frame,frame,..." -> OUT/shot_<frame>.png; UBX_END frame to exit; UBX_DUMP "frame:hexaddr:len,..." -> OUT/dump_<frame>_<addr>.bin
local OUT=os.getenv("UBX_OUT"); local MASH=tonumber(os.getenv("UBX_MASH_UNTIL") or "0")
local RIGHTS=tonumber(os.getenv("UBX_RIGHTS") or "0"); local END=tonumber(os.getenv("UBX_END") or "3000")
local ev={}; for fr,m in string.gmatch(os.getenv("UBX_EVENTS") or "","(%d+):(%d+)") do ev[#ev+1]={tonumber(fr),tonumber(m)} end
local shots={}; for fr in string.gmatch(os.getenv("UBX_SHOTS") or "","(%d+)") do shots[tonumber(fr)]=true end
local dumps={}; for fr,a,l in string.gmatch(os.getenv("UBX_DUMP") or "","(%d+):(%x+):(%d+)") do dumps[#dumps+1]={tonumber(fr),tonumber(a,16),tonumber(l)} end
local f=0
-- UBX_WATCH "hexaddr,..." + UBX_WATCH_FROM frame: first ROM read of one of those addresses from that frame on writes OUT/watch.txt
-- (pc, lr, r0-r12, sp) and OUT/watch_iw.bin / watch_ew.bin (IWRAM, EWRAM)
local WFROM=tonumber(os.getenv("UBX_WATCH_FROM") or "0"); local wdone=false
for a in string.gmatch(os.getenv("UBX_WATCH") or "","(%x+)") do
  emu:setWatchpoint(function()
    if wdone or f<WFROM then return end
    wdone=true
    local o=io.open(OUT.."/watch.txt","w")
    o:write(string.format("frame=%d addr hit pc=%08x lr=%08x sp=%08x\n",f,emu:readRegister("pc"),emu:readRegister("lr"),emu:readRegister("sp")))
    for i=0,12 do o:write(string.format("r%d=%08x\n",i,emu:readRegister("r"..i))) end o:close()
    for _,m in ipairs({{0x3000000,32768,"iw"},{0x2000000,262144,"ew"}}) do local h=io.open(OUT.."/watch_"..m[3]..".bin","wb")
      for i=0,m[2]-1 do h:write(string.char(emu:read8(m[1]+i))) end h:close() end
  end, tonumber(a,16), C.WATCHPOINT_TYPE.READ)
end
callbacks:add("frame", function()
  f=f+1
  local keys=0
  if f<=MASH then
    if f%16<4 then if f%160<16 then keys=(1<<3) else keys=1 end end
    if RIGHTS>0 and f>=900 and f<1000+40*RIGHTS then keys=0
      if f>=960 and (f-960)%40<4 and (f-960)//40<RIGHTS then keys=(1<<4) end end
  else
    for _,e in ipairs(ev) do if f>=e[1] and f<e[1]+4 then keys=keys|e[2] end end
  end
  emu:setKeys(keys)
  if shots[f] then emu:screenshot(string.format("%s/shot_%06d.png",OUT,f)) end
  for _,d in ipairs(dumps) do if d[1]==f then local h=io.open(string.format("%s/dump_%06d_%08x.bin",OUT,f,d[2]),"wb")
    for i=0,d[3]-1 do h:write(string.char(emu:read8(d[2]+i))) end h:close() end end
  if f>=END then os.exit(0) end
end)
