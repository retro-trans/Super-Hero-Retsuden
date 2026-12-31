-- Controller for headless Flycast, used by tools/start_emu.ps1. Same protocol as the fork's tools/headless.lua (one command, one reply),
-- with memory writes for cheats, button combinations and several commands on one line: "press A 4 | advance 30 | shot".
-- Cheats change the running console only, never the disc. They are listed by `cheats` and are off when a session starts.
local emu, pad, cpu, mem = flycast.emulator, flycast.input, flycast.debug, flycast.memory
local buttons = { A = 4, B = 2, X = 1024, Y = 512, START = 8, UP = 16, DOWN = 32, LEFT = 64, RIGHT = 128, UL = 80, UR = 144, DL = 96, DR = 160 }
local froze = {}
local function num(t) local n = tonumber(t); assert(n and n >= 0 and n % 1 == 0, "invalid integer"); return n end
local function hex(n) return string.format("0x%08x", n) end
local write = { [1] = mem.write8, [2] = mem.write16, [4] = mem.write32 }
local read = { [1] = mem.read8, [2] = mem.read16, [4] = mem.read32 }

-- cheat hero | enemy | off: every blank, party HP = maximum / enemy HP = 1 (records: tools/game.py)
local cheat = {}
local function cheats()
    for k = 0, 49 do
        local at = 0x8C118F40 + 88 * k
        if mem.read16(at) ~= 0xFFFF then
            local side, hp = mem.read16(at + 0x16), mem.read16(at + 0x42)
            if side == 0x4000 and cheat.hero and hp > 0 then mem.write16(at + 0x42, mem.read16(at + 0x40))
            elseif side == 0x8000 and cheat.enemy and hp > 1 and hp < 0x8000 then mem.write16(at + 0x42, 1) end
        end
    end
end

local function run(n)                                        -- advance n vertical blanks; frozen values are written before each
    if #froze == 0 and not next(cheat) then
        local h = emu.advance(n)
        if h then return "stop " .. h.reason .. " pc=" .. hex(h.pc) .. (h.address and " address=" .. hex(h.address) .. " value=" .. tostring(h.value) or "") end
        return
    end
    for _ = 1, n do
        for _, f in ipairs(froze) do write[f.size](f.at, f.value) end
        if next(cheat) then cheats() end
        local h = emu.advance(1)
        if h then return "stop " .. h.reason .. " pc=" .. hex(h.pc) .. (h.address and " address=" .. hex(h.address) .. " value=" .. tostring(h.value) or "") end
    end
end

local op = {}
function op.advance(a) return run(num(a[1])) end
function op.press(a)                                         -- press A 4   or   press A+B+X+Y+START 20; L and R are the triggers
    local mask, axes = 0, {}
    for b in a[1]:upper():gmatch("[^+]+") do
        if b == "L" or b == "R" then axes[#axes + 1] = b == "L" and 5 or 6 else mask = mask + assert(buttons[b], "unknown button") end
    end
    if mask > 0 then pad.pressButtons(1, mask) end
    for _, x in ipairs(axes) do pad.setAxis(1, x, 65535) end
    local ok, r = pcall(run, num(a[2] or "4"))
    if mask > 0 then pad.releaseButtons(1, mask) end
    for _, x in ipairs(axes) do pad.setAxis(1, x, 0) end
    assert(ok, r); return r
end
function op.screenshot(a) emu.screenshot(a[1]) end
function op.save(a) emu.saveState(num(a[1])) end
function op.load(a) emu.loadState(num(a[1])) end
function op.read32(a) return hex(mem.read32(num(a[1]))) end
function op.read(a)                                          -- read ADDR SIZE COUNT
    local at, size, t = num(a[1]), num(a[2] or "4"), {}
    for i = 0, num(a[3] or "1") - 1 do t[#t + 1] = string.format("%0" .. size * 2 .. "x", read[size](at + i * size)) end
    return table.concat(t, " ")
end
function op.poke(a) write[num(a[2])](num(a[1]), num(a[3])) end            -- poke ADDR SIZE VALUE
function op.freeze(a) froze[#froze + 1] = { at = num(a[1]), size = num(a[2]), value = num(a[3]) } end
function op.cheat(a) if a[1] == "off" then cheat = {} else cheat[a[1]] = true end end
function op.thaw() froze = {} end
function op.chars()                                          -- slot:id:x:y:hp:max:flags of everybody on the map, then the map's address
    local t = {}
    for k = 0, 49 do
        local at = 0x8C118F40 + 88 * k; local id, p = mem.read16(at), mem.read32(at + 4)
        if id ~= 0xFFFF and p > 0x8C000000 and p < 0x8D000000 then
            t[#t + 1] = table.concat({ k, id, mem.read16(p + 16), mem.read16(p + 18), mem.read16(at + 0x42), mem.read16(at + 0x40), mem.read16(p + 2), p, mem.read16(at + 0x16) }, ":")
        end
    end
    return table.concat(t, " ")
end
function op.cheats() local t = {}; for k in pairs(cheat) do t[#t + 1] = k end; for _, f in ipairs(froze) do t[#t + 1] = hex(f.at) .. ":" .. f.size .. "=" .. f.value end; return #t > 0 and table.concat(t, " ") or "none" end
function op.dump(a)                                          -- dump ADDR LENGTH FILE
    local f, at, n = assert(io.open(a[3], "wb")), num(a[1]), num(a[2])
    for i = 0, n - 4, 4096 do
        local t = {}
        for j = i, math.min(i + 4096, n) - 4, 4 do
            local v = mem.read32(at + j); t[#t + 1] = string.char(v % 256, math.floor(v / 256) % 256, math.floor(v / 65536) % 256, math.floor(v / 16777216) % 256)
        end
        f:write(table.concat(t))
    end
    f:close()
end
op["break"] = function(a) return "id=" .. cpu.breakpoint(num(a[1])) end
function op.watch(a) return "id=" .. cpu.watch(num(a[2]), num(a[3] or "4"), a[1]) end
function op.clear() cpu.clear() end
function op.reg(a) return hex(a[2] and cpu.reg(a[1], num(a[2])) or cpu.reg(a[1])) end
function op.regs() local t = {}; for k, v in pairs(cpu.registers()) do t[#t + 1] = k .. "=" .. hex(v) end; table.sort(t); return table.concat(t, " ") end

io.stdout:setvbuf("no"); print("ready")
for line in io.lines() do
    if line == "quit" then print("ok"); break end
    local ok, r = pcall(function()
        local out = {}
        for part in line:gmatch("[^|]+") do
            local w = {}
            for x in part:gmatch("%S+") do w[#w + 1] = x end
            if #w > 0 then
                local r = assert(op[w[1]], "unknown command " .. w[1])({ table.unpack(w, 2) }); if r then out[#out + 1] = r end
            end
        end
        return table.concat(out, " ; ")
    end)
    print(ok and (r ~= "" and "ok " .. r or "ok") or "error " .. tostring(r):gsub("[\r\n]", " "))
end
