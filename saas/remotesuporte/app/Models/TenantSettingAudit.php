<?php

namespace App\Models;

/**
 * @property array<string, mixed>|null $before
 * @property array<string, mixed>|null $after
 */
final class TenantSettingAudit extends TenantModel
{
    public $timestamps = false;

    protected $guarded = ['*'];

    protected function casts(): array
    {
        return ['before' => 'array', 'after' => 'array', 'created_at' => 'datetime'];
    }
}

