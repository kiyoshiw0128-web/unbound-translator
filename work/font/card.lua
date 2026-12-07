-- throwaway: boot like drive.lua, then page through the intro text slowly and screenshot each page
local OUT=os.getenv("UBX_OUT"); local f=0
callbacks:add("frame", function()
  f=f+1
  local keys=0
  if f<1700 then if f%16<4 then if f%160<16 then keys=(1<<3) else keys=1 end end
  else local k=(f-1700)%150; if k<4 then keys=1 end
    if k==140 then emu:screenshot(string.format("%s/card_%05d.png",OUT,f)) end end
  emu:setKeys(keys)
  if f>=1700+150*26 then os.exit(0) end
end)
