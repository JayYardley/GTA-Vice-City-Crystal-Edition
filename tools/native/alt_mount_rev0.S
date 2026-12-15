/* Experimental UDATA-only mount shim for clean Rev0 CRC32 83A9CDC8.
 * stdcall mount(uint32_t *owned, char *drive); unmount(uint32_t *owned).
 * The caller must initialize owned=0, retain it, serialize all calls, close
 * all file/search handles before unmount, and NEVER write via the foreign X:.
 * Return Win32 error; drive is NUL unless mount succeeds. Not installed yet.
 */
.intel_syntax noprefix
.code32
.text
.global crystal_mount_rev1
.global crystal_unmount_rev1

crystal_mount_rev1:
    push ebp
    mov ebp, esp
    sub esp, 28
    push ebx
    push esi
    mov esi, [ebp+8]               /* ownership token */
    mov ebx, [ebp+12]              /* output drive */
    test ebx, ebx
    jz .Lbad_arg
    mov byte ptr [ebx], 0
    test esi, esi
    jz .Lbad_arg
    cmp dword ptr [esi], 0
    jne .Lbusy
    /* Require the intended certificate and the configured alternate ID. */
    mov eax, [0x10118]
    cmp eax, 0x10184
    jne .Ldenied
    cmp dword ptr [eax+8], 0x5454000f
    jne .Ldenied
    cmp dword ptr [eax+0x5c], 0x54540073
    jne .Ldenied
    /* Never use or remove an X: mapping we did not establish. */
    mov dword ptr [ebp-16], 0
    mov dword ptr [ebp-12], 0x2b9060  /* ANSI_STRING for \??\X: */
    mov dword ptr [ebp-8], 0x40       /* OBJ_CASE_INSENSITIVE */
    lea eax, [ebp-16]
    push eax
    lea eax, [ebp-4]
    push eax
    call dword ptr [0x28e0ac]        /* NtOpenSymbolicLinkObject */
    test eax, eax
    js .Lcheck_absent
    push dword ptr [ebp-4]
    call dword ptr [0x28df6c]        /* NtClose */
    mov eax, 183                     /* ERROR_ALREADY_EXISTS */
    jmp .Lmount_exit
.Lcheck_absent:
    cmp eax, 0xc0000034              /* STATUS_OBJECT_NAME_NOT_FOUND only */
    jne .Lmount_convert
    /* Native SDK directory-to-drive helper: same 6-argument ABI in Rev1.
     * All optional flags are zero, as in Rev1's UDATA branch. The child
     * directory is opened, not created. The UDATA parent already exists
     * during normal game execution; helper's parent open is OPEN_IF.
     */
    mov dword ptr [ebp-28], 0x34353435  /* "5454" */
    mov dword ptr [ebp-24], 0x33373030  /* "0073" */
    mov byte ptr [ebp-20], 0
    push 0
    push 0
    push 0
    lea eax, [ebp-28]
    push eax
    push 0x2b9468                    /* UDATA root ANSI_STRING */
    push 0x2b9060                    /* X: symbolic-link ANSI_STRING */
    call 0x19541a                    /* callee pops 24 bytes */
    test eax, eax
    js .Lmount_convert
    mov dword ptr [esi], 1
    mov byte ptr [ebx], 'X'
    xor eax, eax
    jmp .Lmount_exit
.Lmount_convert:
    push eax
    call dword ptr [0x28e038]        /* RtlNtStatusToDosError */
    jmp .Lmount_exit
.Lbad_arg:
    mov eax, 87
    jmp .Lmount_exit
.Lbusy:
    mov eax, 170
    jmp .Lmount_exit
.Ldenied:
    mov eax, 5
.Lmount_exit:
    pop esi
    pop ebx
    leave
    ret 8

crystal_unmount_rev1:
    push esi
    mov esi, [esp+8]
    test esi, esi
    jz .Lunmount_bad
    cmp dword ptr [esi], 1
    jne .Lunmount_bad
    push 0x2b9060
    call dword ptr [0x28e0b0]       /* IoDeleteSymbolicLink */
    test eax, eax
    js .Lunmount_convert            /* retain token on failure */
    mov dword ptr [esi], 0
    xor eax, eax
    jmp .Lunmount_exit
.Lunmount_convert:
    push eax
    call dword ptr [0x28e038]
    jmp .Lunmount_exit
.Lunmount_bad:
    mov eax, 87
.Lunmount_exit:
    pop esi
    ret 4
