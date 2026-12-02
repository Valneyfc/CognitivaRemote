<?php

namespace App\Models;

use App\Enums\TenantRole;
use Illuminate\Database\Eloquent\Relations\Pivot;

/**
 * @property TenantRole $role
 * @property bool $is_active
 */
class TenantMembership extends Pivot
{
    protected $table = 'tenant_user';

    public $incrementing = true;

    protected $guarded = ['id'];

    protected function casts(): array
    {
        return [
            'role' => TenantRole::class,
            'is_active' => 'boolean',
        ];
    }
}

