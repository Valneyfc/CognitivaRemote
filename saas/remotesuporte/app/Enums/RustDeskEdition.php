<?php

namespace App\Enums;

enum RustDeskEdition: string
{
    case OSS = 'oss';
    case PRO = 'pro';

    public function label(): string
    {
        return match ($this) {
            self::OSS => 'RustDesk OSS',
            self::PRO => 'RustDesk Pro',
        };
    }
}

