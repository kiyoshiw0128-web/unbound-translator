-- Runs the ROM's own DexNav HUD text routine (OutlinedFontDraw, 0x9D7620) once and dumps what it drew.
-- No savestate needed: from frame UBX_AT on, the next call of ReadKeys (0x80005E8, called once per main-loop pass)
-- is detoured: gStringVar4 = UBX_TEXT (hex), r0 = sprite 0, r1 = 0x100 (the move/ability canvas size),
-- lr = ReadKeys, pc = OutlinedFontDraw. When it returns into ReadKeys, the 256-byte canvas it copied to OBJ VRAM
-- (tile number of gSprites[0]) goes to OUT/canvas.bin, r0-r3/lr are restored and the game carries on.
-- env: UBX_OUT dir, UBX_TEXT hex bytes ending in ff, UBX_AT frame, UBX_END frame.
local OUT=os.getenv("UBX_OUT"); local AT=tonumber(os.getenv("UBX_AT") or "600"); local END=tonumber(os.getenv("UBX_END") or "900")
local TEXT=os.getenv("UBX_TEXT")
local READKEYS, DRAW, STRVAR4, SPRITES = 0x080005E8, 0x089D7620, 0x02021D18, 0x0202063C
local f, state, saved = 0, 0, {}
local function log(s) local o=io.open(OUT.."/call.txt","a") o:write(s.."\n") o:close() end
emu:setBreakpoint(function()
  if f < AT or state == 2 then return end
  if state == 0 then
    local i = 0
    for h in string.gmatch(TEXT, "%x%x") do emu:write8(STRVAR4 + i, tonumber(h, 16)); i = i + 1 end
    for _, r in ipairs({"r0","r1","r2","r3","lr"}) do saved[r] = emu:readRegister(r) end
    emu:writeRegister("r0", 0); emu:writeRegister("r1", 0x100)
    emu:writeRegister("lr", READKEYS + 1); emu:writeRegister("pc", DRAW)
    state = 1; log(string.format("frame %d: call OutlinedFontDraw, %d text bytes", f, i))
  else
    local tile = emu:read16(SPRITES + 4) & 0x3FF
    local h = io.open(OUT.."/canvas.bin", "wb")
    for i = 0, 255 do h:write(string.char(emu:read8(0x06010000 + tile * 32 + i))) end h:close()
    for r, v in pairs(saved) do emu:writeRegister(r, v) end
    state = 2; log(string.format("frame %d: returned, canvas at OBJ tile %d dumped, sp=%08x", f, tile, emu:readRegister("sp")))
  end
end, READKEYS)
callbacks:add("frame", function()
  f = f + 1
  emu:setKeys((f % 16 < 4 and f < AT - 60) and 1 or 0)
  if f == END then emu:screenshot(OUT.."/after.png"); os.exit(0) end
end)
