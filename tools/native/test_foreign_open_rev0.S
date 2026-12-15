/* Linux i386, no libc. Test real assembly against fake native openers. */
.intel_syntax noprefix
.code32
.text
.global _start, native_shared_open, native_stream_open, native_rb_mode
.macro CHECK condition
    j\condition 1f
    jmp fail
1:
.endm
.macro CALL_FOREIGN path, expected
    push offset \path
    call crystal_open_foreign_rb
    add esp, 4
    cmp eax, \expected
    CHECK e
.endm
_start:
    mov ebp, esp
    mov ebx, 0x11223344
    mov esi, 0x55667788
    mov edi, 0x12345678
    CALL_FOREIGN valid, 0x1234
    cmp esp, ebp
    CHECK e
    cmp ebx, 0x11223344
    CHECK e
    cmp esi, 0x55667788
    CHECK e
    cmp edi, 0x12345678
    CHECK e
    CALL_FOREIGN wrong_drive, 0
    CALL_FOREIGN wrong_slash, 0
    CALL_FOREIGN wrong_hex, 0
    CALL_FOREIGN wrong_end, 0
    CALL_FOREIGN wrong_nul, 0
    push 0
    call crystal_open_foreign_rb
    add esp, 4
    test eax, eax
    CHECK z
    cmp dword ptr [stream_calls], 1
    CHECK e
    /* Native tail-call preserves original logical name and mode. */
    mov eax, 0x76543210
    xor edx, edx
    push offset write_mode
    call crystal_route_read
    add esp, 4
    cmp eax, 0x5678
    CHECK e
    cmp dword ptr [native_calls], 1
    CHECK e
    /* Foreign write-like mode must never reach either native opener. */
    mov edx, offset valid
    push offset write_mode
    call crystal_route_read
    add esp, 4
    test eax, eax
    CHECK z
    cmp dword ptr [stream_calls], 1
    CHECK e
    cmp dword ptr [native_calls], 1
    CHECK e
    /* Both foreign read calls must send the exact same physical path. */
    mov edx, offset valid
    push offset native_rb_mode
    call crystal_route_read
    add esp, 4
    cmp eax, 0x1234
    CHECK e
    mov edx, offset valid
    push offset native_rb_mode
    call crystal_route_read
    add esp, 4
    cmp eax, 0x1234
    CHECK e
    /* Failure propagates, without logical-name fallback. */
    mov dword ptr [stream_result], 0
    mov edx, offset valid
    push offset native_rb_mode
    call crystal_route_read
    add esp, 4
    test eax, eax
    CHECK z
    cmp dword ptr [stream_calls], 4
    CHECK e
    cmp dword ptr [native_calls], 1
    CHECK e
    cmp esp, ebp
    CHECK e
    xor ebx, ebx
    jmp exit
fail:
    mov ebx, 1
exit:
    mov eax, 1
    int 0x80
native_shared_open:
    cmp eax, 0x76543210
    CHECK e
    cmp dword ptr [esp+4], offset write_mode
    CHECK e
    inc dword ptr [native_calls]
    mov eax, 0x5678
    ret
native_stream_open:
    cmp dword ptr [esp+8], offset native_rb_mode
    CHECK e
    mov eax, dword ptr [esp+4]
    xor ecx, ecx
.Lcompare:
    mov dl, byte ptr [eax+ecx]
    cmp dl, byte ptr [expected_path+ecx]
    CHECK e
    inc ecx
    test dl, dl
    jne .Lcompare
    inc dword ptr [stream_calls]
    mov eax, dword ptr [stream_result]
    ret
.data
native_rb_mode: .asciz "rb"
write_mode: .asciz "wb"
valid: .asciz "X:\\012345aBcDeF\\"
wrong_drive: .asciz "U:\\012345aBcDeF\\"
wrong_slash: .asciz "X:/012345aBcDeF\\"
wrong_hex: .asciz "X:\\012345aBcDeG\\"
wrong_end: .asciz "X:\\012345aBcDeF/"
wrong_nul: .asciz "X:\\012345aBcDeF\\x"
expected_path: .asciz "X:\\012345aBcDeF\\Data.b"
stream_calls: .long 0
native_calls: .long 0
stream_result: .long 0x1234
.section .note.GNU-stack,"",@progbits
