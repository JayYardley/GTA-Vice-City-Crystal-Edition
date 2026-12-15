/* Calibration P01 (5714A7B6) recovery extension. Link at 005D8AA0.
 * No retail CALL changes. Keep the existing dirty/quarantine flag.
 * Status and missed-draw counter occupy unused zeroed RW-bank words. */
.intel_syntax noprefix
.code32
.text
.global open_reset, watch, pad_fail, camera_fail, setup_fail, render_fail, draw_success
.set status, 0x5d41a0
.set misses, 0x5d41a4
.set reset, 0x5d563e
open_reset:
    xor edi, edi
    mov dword ptr [0x5d4014], edi
    mov dword ptr [misses], edi
    mov dword ptr [status], 0x10
    jmp 0x5d58a4
watch:
    inc dword ptr [misses]
    cmp dword ptr [misses], 8
    jae .Lwatch_fail
    mov edx, dword ptr [0x2c7c8c]
    jmp 0x5d59af
.Lwatch_fail:
    mov dword ptr [status], 5
    jmp 0x5d599f
pad_fail:
    mov dword ptr [status], 4
    jmp 0x5d599f
camera_fail:
    mov dword ptr [status], 1
    leave
    jmp reset
setup_fail:
    mov dword ptr [status], 2
    leave
    jmp reset
render_fail:
    mov dword ptr [status], 3
    leave
    jmp reset
draw_success:
    mov dword ptr [0x5d4008], 1
    mov dword ptr [misses], 0
    mov dword ptr [status], 0x11
    jmp 0x5d5d1f
