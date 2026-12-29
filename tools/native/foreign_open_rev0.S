/* Rev0 native read-only stream adapter. Not installed as an XBE hook.
 * Link native_shared_open=0x13164c, native_stream_open=0x199f73,
 * native_rb_mode=0x29add8 for the clean Rev0 binary (83A9CDC8).
 */
.intel_syntax noprefix
.code32
.text
.global crystal_open_foreign_rb
.global crystal_route_read

/* cdecl: const char directory[17]; exact X:\ + 12 hex + \ + NUL.
 * Caller must own the alternate mount and bind the physical directory
 * to an explicitly selected entry. Returns native FILE* or NULL.
 * Never creates a directory, writes, or falls back to a native save.
 */
crystal_open_foreign_rb:
    push ebp
    mov ebp, esp
    push esi
    push edi
    sub esp, 24
    mov esi, dword ptr [ebp+8]
    xor eax, eax
    test esi, esi
    jz .Lreturn
    cmp word ptr [esi], 0x3a58
    jne .Lreturn
    cmp byte ptr [esi+2], 0x5c
    jne .Lreturn
    cmp word ptr [esi+15], 0x005c
    jne .Lreturn
    lea edi, [esi+3]
    mov ecx, 12
.Lhex:
    mov dl, byte ptr [edi]
    cmp dl, '0'
    jb .Lreturn
    cmp dl, '9'
    jbe .Lnext
    or dl, 0x20
    cmp dl, 'a'
    jb .Lreturn
    cmp dl, 'f'
    ja .Lreturn
.Lnext:
    inc edi
    dec ecx
    jnz .Lhex
    mov edi, esp
    mov ecx, dword ptr [esi]
    mov dword ptr [edi], ecx
    mov ecx, dword ptr [esi+4]
    mov dword ptr [edi+4], ecx
    mov ecx, dword ptr [esi+8]
    mov dword ptr [edi+8], ecx
    mov ecx, dword ptr [esi+12]
    mov dword ptr [edi+12], ecx
    mov dword ptr [edi+16], 0x61746144 /* Data */
    mov dword ptr [edi+20], 0x0000622e /* .b\0 */
    push offset native_rb_mode
    push edi
    call native_stream_open
    add esp, 8
.Lreturn:
    add esp, 24
    pop edi
    pop esi
    pop ebp
    ret

/* Explicit dispatch ABI, NOT a drop-in call-site replacement:
 * EAX = original logical name, [ESP+4] = original mode pointer;
 * EDX = trusted physical directory pointer, or zero for native route.
 * Both original call sites must get the same physical selection from
 * a future controller, never from ambient EDX. Caller cleans stack.
 */
crystal_route_read:
    test edx, edx
    jz native_shared_open
    cmp dword ptr [esp+4], offset native_rb_mode
    jne .Lreject
    push edx
    call crystal_open_foreign_rb
    add esp, 4
    ret
.Lreject:
    xor eax, eax
    ret
.section .note.GNU-stack,"",@progbits
