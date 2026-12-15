/* One-shot read-only foreign save enumeration. Linked after mount shim.
 * Preserves incoming registers, flags and Win32 last-error value.
 * No game slot arrays or save writers are touched. With CRYSTAL_READ_PROBE,
 * only a bounded read from each of the first eight foreign Data.b files occurs.
 */
.intel_syntax noprefix
.code32
.text
.global crystal_probe_hook
.global crystal_probe_state
crystal_probe_hook:
    pushfd
    pushad
    xor eax, eax
    mov edx, 1
    lock cmpxchg dword ptr [crystal_probe_state+4], edx
    jne .Lscan_done
    cld
    call 0x192102                   /* GetLastError */
    mov ebx, eax
    push offset crystal_probe_state+20
    push offset crystal_probe_state+16
    call crystal_mount_rev1
    mov [crystal_probe_state+8], eax
    test eax, eax
    jne .Lscan_complete
    sub esp, 0x400                  /* private XGAME_FIND_DATA scratch */
    mov edi, esp
    xor eax, eax
    mov ecx, 0x100
    rep stosd
    mov edi, esp
    push 0
    call 0x19212a
    push edi
    push offset .Lscan_root
    call 0x1935fe                   /* XFindFirstSaveGame */
    cmp eax, -1
    je .Lfirst_failed
    mov esi, eax
    mov dword ptr [crystal_probe_state+24], 1
.Lscan_read_entry:
.ifdef CRYSTAL_READ_PROBE
    mov ecx, [crystal_probe_state+24]
    dec ecx
    cmp ecx, 8
    jae .Lscan_next
    call crystal_read_entry
    test eax, eax
    jz .Lscan_next
    mov dword ptr [crystal_probe_state+28], 5
    jmp .Lscan_close
.endif
.Lscan_next:
    cmp dword ptr [crystal_probe_state+24], 256
    jae .Lscan_limit
    push 0
    call 0x19212a
    push edi
    push esi
    call 0x193708                   /* XFindNextSaveGame */
    test eax, eax
    jz .Lnext_failed
    inc dword ptr [crystal_probe_state+24]
    jmp .Lscan_read_entry
.Lscan_limit:
    mov dword ptr [crystal_probe_state+28], 3
    jmp .Lscan_close
.Lnext_failed:
    call 0x192102
    mov [crystal_probe_state+32], eax
    mov dword ptr [crystal_probe_state+28], 4
    cmp eax, 18                     /* ERROR_NO_MORE_FILES */
    jne .Lscan_close
    mov dword ptr [crystal_probe_state+28], 2
.Lscan_close:
    push 0
    call 0x19212a
    push esi
    call 0x19374f                   /* XFindClose */
    mov [crystal_probe_state+36], eax
    test eax, eax
    jnz .Lscan_release
    call 0x192102
    mov [crystal_probe_state+40], eax
    add esp, 0x400
    jmp .Lscan_complete              /* close failed: retain owned link */
.Lfirst_failed:
    call 0x192102
    mov [crystal_probe_state+32], eax
    mov dword ptr [crystal_probe_state+28], 4
    cmp eax, 18
    jne .Lscan_release
    mov dword ptr [crystal_probe_state+28], 2
.Lscan_release:
    add esp, 0x400
.ifdef CRYSTAL_READ_PROBE
    cmp dword ptr [crystal_probe_state+28], 5
    je .Lscan_complete
.endif
    push offset crystal_probe_state+16
    call crystal_unmount_rev1
    mov [crystal_probe_state+12], eax
.Lscan_complete:
    push ebx
    call 0x19212a                   /* SetLastError */
    mov dword ptr [crystal_probe_state+4], 2
.Lscan_done:
    popad
    popfd
    push ebp
    mov ebp, esp
    sub esp, 0x740
    jmp 0x13134e
.Lscan_root:
    .byte 0x58, 0x3a, 0x5c, 0
.balign 4
crystal_probe_state:
    /* Existing mount probe prefix, followed by count/status/errors. */
    .long 0x31544d43, 0, 0xffffffff, 0xffffffff, 0, 0
    .long 0, 0, 0xffffffff, 0xffffffff, 0xffffffff, 0x314e4353
