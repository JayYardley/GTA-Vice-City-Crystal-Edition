.intel_syntax noprefix
.code32
.text
.global video_hook, enum_hook, selected_hook, samples_hook
/* Link at VA 0x5d4000. Build with GNU as --32 and ld -m elf_i386. */
video_hook:
    call 0x1937fd
    test al, 2
    jz 0x175190
    or dword ptr [ebp-0x2c], 0x50
    mov esi, 720
    mov dword ptr [0x2c090c], 1280
    mov dword ptr [0x2c0908], esi
    mov byte ptr [0x3d0050], 0
    mov al, 4
    call 0x1809ee
    mov dword ptr [0x52a8ec], 0x3f800000
    jmp 0x1751cc
.balign 16,0x90
enum_hook:
    pop ecx
    pop ecx
    cmp dword ptr [0x2c090c], 1280
    jne .Lretail
    cmp dword ptr [ebp-0x1c], 1280
    jne 0x1750e7
    cmp dword ptr [ebp-0x18], 720
    jne 0x1750e7
    jmp 0x1750db
.Lretail:
    cmp dword ptr [ebp-0x1c], 640
    jne 0x1750e7
    cmp dword ptr [ebp-0x18], 480
    jne 0x1750e7
    jmp 0x1750db
.balign 16,0x90
selected_hook:
    mov eax, dword ptr [ebp-0x1c]
    mov dword ptr [0x3c70f4], eax
    mov eax, dword ptr [ebp-0x18]
    mov dword ptr [0x3c70f8], eax
    jmp 0x17510e
.balign 16,0x90
samples_hook:
    mov dword ptr [ebp-0x38], 0x1021
    cmp dword ptr [0x2c090c], 1280
    jne 0x175208
    mov dword ptr [ebp-0x38], 0x11
    jmp 0x175208
