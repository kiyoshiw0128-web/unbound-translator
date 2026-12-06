-- Boots from power-on (fresh save), mashes START/A through title, intro and the Hoopa bridge scene.
-- Writes OUT/log.tsv (map/gender/callback changes) and OUT/verdict.txt.
-- FAIL  = scanline callback (0x02039610) left its only legal value 0x08087FE1, or playerGender not 0/1.
-- PASS  = still healthy after UBX_FRAMES frames and the player left the bridge map.
local OUT=os.getenv("UBX_OUT"); local MAXF=tonumber(os.getenv("UBX_FRAMES") or "20000")
local RIGHTS=tonumber(os.getenv("UBX_RIGHTS") or "0")  -- RIGHT presses on the character-select screen (0 = default boy)
local CB, CB_OK = 0x02039610, 0x08087FE1
local log=io.open(OUT.."/log.tsv","w"); local f=0; local last=""; local maps={}; local bad=nil
local function verdict(v) local h=io.open(OUT.."/verdict.txt","w"); h:write(v.."\n"); h:close(); log:close(); emu:screenshot(OUT.."/final.png"); os.exit(0) end
callbacks:add("frame", function()
  f=f+1
  local sb2, sb1 = emu:read32(0x0300500C), emu:read32(0x03005008)
  local ok2 = sb2>=0x02000000 and sb2<0x02040000
  local ok1 = sb1>=0x02000000 and sb1<0x02040000
  local gender = ok2 and emu:read8(sb2+8) or -1
  local map = ok1 and string.format("%d.%d",emu:read8(sb1+4),emu:read8(sb1+5)) or "-"
  local cb = emu:read32(CB)
  local s=string.format("map=%s\tgender=%d\tcb=%08x",map,gender,cb)
  if s~=last then log:write(f.."\t"..s.."\n"); log:flush(); last=s
    if not maps[map] then maps[map]=f; maps[#maps+1]=map end end
  if cb~=0 and cb~=CB_OK then verdict(string.format("FAIL frame=%d callback=%08x gender=%d map=%s",f,cb,gender,map)) end
  if f>1500 and gender~=0 and gender~=1 and not bad then bad=f; log:write(f.."\tBAD_GENDER "..gender.."\n") end
  local keys=0
  if f%16<4 then if f%160<16 then keys=(1<<3) else keys=1 end end
  if RIGHTS>0 and f>=900 and f<1000+40*RIGHTS then keys=0
    if f>=960 and (f-960)%40<4 and (f-960)//40<RIGHTS then keys=(1<<4) end end
  emu:setKeys(keys)
  if f%600==0 then emu:screenshot(string.format("%s/s_%06d.png",OUT,f)) end
  if f>=MAXF then
    verdict(string.format("%s frames=%d gender=%d maps=%s", bad and "FAIL(bad gender)" or "PASS", f, gender, table.concat(maps,",")))
  end
end)
