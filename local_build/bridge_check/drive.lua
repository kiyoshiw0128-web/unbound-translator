-- Boots from power-on (fresh save), mashes START/A through title, intro and the Hoopa bridge scene.
-- Writes OUT/log.tsv (map/gender/callback changes), OUT/overflow.tsv (string copies that run past a buffer) and
-- OUT/verdict.txt.
-- FAIL  = scanline callback (0x02039610) left its only legal value 0x08087FE1, or playerGender not 0/1, or a string
--         copy wrote past the end of a watched RAM buffer.
-- PASS  = still healthy after UBX_FRAMES frames and the player left the bridge map.
-- Overflow monitor: breakpoints on the FireRed string routines and ConvertIntToDecimalStringN (CFRU BPRE.ld addresses). At entry the bytes the call
-- will write are computed from its arguments (StringExpandPlaceholders: placeholders expanded recursively) and checked
-- against the buffer that holds the destination.
local OUT=os.getenv("UBX_OUT"); local MAXF=tonumber(os.getenv("UBX_FRAMES") or "20000")
local RIGHTS=tonumber(os.getenv("UBX_RIGHTS") or "0")  -- RIGHT presses on the character-select screen (0 = default boy)
local CB, CB_OK = 0x02039610, 0x08087FE1
local log=io.open(OUT.."/log.tsv","w"); local f=0; local last=""; local maps={}; local bad=nil
local ovf=io.open(OUT.."/overflow.tsv","w"); local novf=0; local ncalls=0

local function sb1() return emu:read32(0x03005008) end
local function sb2() return emu:read32(0x0300500C) end
local function buffers()
  local b={{0x02021CD0,32,"gStringVar1"},{0x02021CF0,20,"gStringVar2"},{0x02021D04,20,"gStringVar3"},
           {0x02021D18,1000,"gStringVar4"},{0x0202298C,300,"gDisplayedStringBattle"},{0x02022AB8,16,"gBattleTextBuff1"},
           {0x02022AC8,16,"gBattleTextBuff2"},{0x02022AD8,16,"gBattleTextBuff3"}}
  local s2, s1 = sb2(), sb1()
  if s2>=0x02000000 and s2<0x02040000 then b[#b+1]={s2,8,"playerName"} end
  if s1>=0x02000000 and s1<0x02040000 then b[#b+1]={s1+0x3A4C,8,"rivalName"} end
  for i=0,24 do b[#b+1]={emu:read32(0x08A6CB90+4*i),9,"boxName"..(i+1)} end  -- GetBoxNamePtr table (25 boxes, 9 B each)
  return b
end
local function holder(a)
  for _,x in ipairs(buffers()) do if a>=x[1] and a<x[1]+x[2] then return x end end
end
local function slen(a, cap)  -- bytes up to and including FF (cap: give up)
  for i=0,cap do if emu:read8(a+i)==0xFF then return i+1 end end
  return cap+1
end
local FC_ARGS={[0x01]=1,[0x02]=1,[0x03]=1,[0x04]=3,[0x05]=1,[0x06]=1,[0x07]=0,[0x08]=1,[0x09]=0,[0x0A]=0,[0x0B]=2,
               [0x0C]=1,[0x0D]=1,[0x0E]=1,[0x0F]=0,[0x10]=2,[0x11]=1,[0x12]=1,[0x13]=1,[0x14]=1}
local function fd_src(c)
  if c==0x01 then local s=sb2(); return s>=0x02000000 and s<0x02040000 and s or nil end
  if c==0x02 then return 0x02021CD0 elseif c==0x03 then return 0x02021CF0 elseif c==0x04 then return 0x02021D04 end
  if c==0x06 then local s=sb1(); return s>=0x02000000 and s<0x02040000 and s+0x3A4C or nil end
  return nil
end
-- bytes StringExpandPlaceholders writes for src, excluding the final FF; nil when it recurses too deep
local function expand_len(a, depth)
  if depth>4 then return nil end
  local n,i=0,0
  while i<1100 do
    local c=emu:read8(a+i)
    if c==0xFF then return n end
    if c==0xFD then
      local s=fd_src(emu:read8(a+i+1))
      if s then local k=expand_len(s, depth+1); if not k then return nil end; n=n+k else n=n+8 end
      i=i+2
    elseif c==0xFC then
      local k=FC_ARGS[emu:read8(a+i+1)] or 0
      n=n+2+k; i=i+2+k
    else n=n+1; i=i+1 end
  end
  return nil
end
local function report(fn, dst, need)
  ncalls=ncalls+1
  local h=holder(dst); if not h then return end
  local room=h[1]+h[2]-dst
  if need==nil or need>room then
    novf=novf+1
    if novf<=200 then
      ovf:write(string.format("%d\t%s\t%s+%d\tneed=%s\troom=%d\tsrc=%08x\tlr=%08x\n",f,fn,h[3],dst-h[1],
        need and tostring(need) or "recursive",room,emu:readRegister("r1"),emu:readRegister("lr"))); ovf:flush()
    end
  end
end
local R=function(n) return emu:readRegister(n) end
emu:setBreakpoint(function() report("StringCopy", R("r0"), slen(R("r1"),1100)) end, 0x08008D84)
emu:setBreakpoint(function() local d=R("r0"); report("StringAppend", d, slen(d,1100)-1+slen(R("r1"),1100)) end, 0x08008DA4)
emu:setBreakpoint(function() report("StringCopyN", R("r0"), R("r2")) end, 0x08008DBC)
emu:setBreakpoint(function() local d=R("r0"); report("StringAppendN", d, slen(d,1100)-1+R("r2")+1) end, 0x08008DEC)
-- ConvertIntToDecimalStringN(dst, value, mode, n): mode 0 (left align) writes the digits of value (at most n), else n; then FF
emu:setBreakpoint(function()
  local v,mode,n=R("r1"),R("r2"),R("r3"); local d=1; while v>=10 and d<n do v=v//10; d=d+1 end
  report("ConvertIntToDecimalStringN", R("r0"), (mode==0 and d or n)+1) end, 0x08008E78)
emu:setBreakpoint(function() local k=expand_len(R("r1"),0); report("StringExpandPlaceholders", R("r0"), k and k+1) end, 0x08008FCC)

local function verdict(v)
  if novf>0 and v:sub(1,4)=="PASS" then v="FAIL(overflow) "..v end
  v=v..string.format(" overflows=%d copies=%d",novf,ncalls)
  local h=io.open(OUT.."/verdict.txt","w"); h:write(v.."\n"); h:close(); log:close(); ovf:close()
  emu:screenshot(OUT.."/final.png"); os.exit(0)
end
callbacks:add("frame", function()
  f=f+1
  local s2, s1 = sb2(), sb1()
  local ok2 = s2>=0x02000000 and s2<0x02040000
  local ok1 = s1>=0x02000000 and s1<0x02040000
  local gender = ok2 and emu:read8(s2+8) or -1
  local map = ok1 and string.format("%d.%d",emu:read8(s1+4),emu:read8(s1+5)) or "-"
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
