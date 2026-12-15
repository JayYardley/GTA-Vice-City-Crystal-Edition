/* Read only the fixed SCM-header prefix from a physical foreign Data.b.
 * Called with EDI = XGAME_FIND_DATA, ECX = record index (0..7).
 * EAX = 1 only if CloseHandle failed; caller must retain the mount.
 * Preserves EBX, ESI, EDI, EBP. No game globals or save APIs are used.
 */
.intel_syntax noprefix
.code32
.text
.global crystal_read_entry
.global crystal_read_state
crystal_read_entry:
    push ebp
    mov ebp, esp
    sub esp, 0x240
    push ebx
    push esi
    push edi
    xor eax, eax
    cmp ecx, 8
    jae .Lrd_exit
    imul ebx, ecx, 52
    add ebx, offset crystal_read_state+8
    mov dword ptr [ebx+16], 1       /* invalid path unless proved otherwise */
    cmp word ptr [edi+0x140], 0x3a58
    jne .Lrd_ok_exit
    cmp byte ptr [edi+0x142], 0x5c
    jne .Lrd_ok_exit
    cmp word ptr [edi+0x14f], 0x005c
    jne .Lrd_ok_exit
    lea esi, [edi+0x143]
    mov ecx, 12
.Lrd_hex:
    mov al, [esi]
    cmp al, '0'
    jb .Lrd_ok_exit
    cmp al, '9'
    jbe .Lrd_hex_next
    or al, 0x20
    cmp al, 'a'
    jb .Lrd_ok_exit
    cmp al, 'f'
    ja .Lrd_ok_exit
.Lrd_hex_next:
    inc esi
    dec ecx
    jnz .Lrd_hex
    lea esi, [edi+0x140]
    mov edi, ebx
    cld
    mov ecx, 4
    rep movsd                      /* 16-byte directory identity */
    mov esi, ebx
    lea edi, [ebp-0x28]
    mov ecx, 4
    rep movsd
    mov dword ptr [edi], 0x61746144 /* Data */
    mov dword ptr [edi+4], 0x0000622e /* .b + NUL */
    push 0                         /* template */
    push 0x80                      /* FILE_ATTRIBUTE_NORMAL */
    push 3                         /* OPEN_EXISTING */
    push 0                         /* security */
    push 1                         /* FILE_SHARE_READ */
    push 0x80000000                /* GENERIC_READ */
    lea eax, [ebp-0x28]
    push eax
    call 0x1911f8                  /* CreateFileA */
    cmp eax, -1
    jne .Lrd_read
    mov dword ptr [ebx+16], 2
    call 0x192102
    mov [ebx+20], eax
    jmp .Lrd_ok_exit
.Lrd_read:
    mov esi, eax
    push 0                         /* synchronous ReadFile */
    lea eax, [ebx+24]
    push eax
    push 0x20b
    lea eax, [ebp-0x240]
    push eax
    push esi
    call 0x191665
    test eax, eax
    jnz .Lrd_length
    mov dword ptr [ebx+16], 3
    call 0x192102
    mov [ebx+20], eax
    jmp .Lrd_close
.Lrd_length:
    mov dword ptr [ebx+16], 4
    cmp dword ptr [ebx+24], 0x20b
    jne .Lrd_close
    mov dword ptr [ebx+16], 5
    lea eax, [ebp-0x240]
    mov edx, [eax]
    mov [ebx+28], edx
    mov edx, [eax+0x1f8]
    mov [ebx+32], edx
    mov edx, [eax+0x200]
    mov [ebx+36], edx
    mov edx, [eax+0x207]
    mov [ebx+40], edx
.Lrd_close:
    push esi
    call 0x1921d4                  /* CloseHandle */
    mov [ebx+44], eax
    test eax, eax
    jnz .Lrd_ok_exit
    call 0x192102
    mov [ebx+48], eax
    mov eax, 1
    jmp .Lrd_exit
.Lrd_ok_exit:
    xor eax, eax
.Lrd_exit:
    pop edi
    pop esi
    pop ebx
    leave
    ret
.balign 4
crystal_read_state:
    .long 0x31304452, 8            /* RD01, maximum records */
    .zero 8*52
