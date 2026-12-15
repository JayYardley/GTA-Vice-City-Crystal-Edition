/* Clean Rev0 83A9CDC8. Native XAPI stdcall entry points.
 * Source only until storage lifetime and boot hook are qualified.
 * cdecl int ce_rev0_ensure_ini(const char *embedded, unsigned bytes);
 * Returns 1 created, 0 already exists, -1 open error / bad template,
 * -2 write/close error (incomplete file may remain).
 * NEVER opens an existing INI for writing. No delete, no truncate.
 * Caller supplies final embedded template, without its terminating NUL.
 * Call after T: is available, outside render/input hot paths.
 * XAPI last-error is clobbered; a future detour must save/restore it.
 */
.intel_syntax noprefix
.code32
.text
.global ce_rev0_ensure_ini
ce_rev0_ensure_ini:
    push ebp
    mov ebp, esp
    push ebx
    push esi
    sub esp, 4
    mov eax, -1
    cmp dword ptr [ebp+8], 0
    je .Ldone
    mov ecx, [ebp+12]
    test ecx, ecx
    jz .Ldone
    cmp ecx, 65536
    ja .Ldone
    push 0
    push 0x80
    push 1                     /* CREATE_NEW, never CREATE_ALWAYS */
    push 0
    push 0
    push 0x40000000            /* GENERIC_WRITE */
    push offset ce_ini_path
    call 0x1911f8              /* CreateFileA */
    cmp eax, -1
    jne .Lwrite
    call 0x192102              /* GetLastError */
    cmp eax, 80                /* ERROR_FILE_EXISTS */
    je .Lexists
    cmp eax, 183               /* ERROR_ALREADY_EXISTS */
    je .Lexists
    mov eax, -1
    jmp .Ldone
.Lexists:
    xor eax, eax
    jmp .Ldone
.Lwrite:
    mov esi, eax
    mov dword ptr [ebp-12], 0
    push 0
    lea eax, [ebp-12]
    push eax
    push dword ptr [ebp+12]
    push dword ptr [ebp+8]
    push esi
    call 0x191752              /* WriteFile */
    mov ebx, -2
    test eax, eax
    jz .Lclose
    mov eax, [ebp-12]
    cmp eax, [ebp+12]
    jne .Lclose
    mov ebx, 1
.Lclose:
    push esi
    call 0x1921d4              /* CloseHandle */
    test eax, eax
    jnz .Lresult
    mov ebx, -2
.Lresult:
    mov eax, ebx
.Ldone:
    add esp, 4
    pop esi
    pop ebx
    leave
    ret
.section .rodata
.global ce_ini_path
ce_ini_path:
    .asciz "T:\\CrystalHD.ini"
.section .note.GNU-stack,"",@progbits
