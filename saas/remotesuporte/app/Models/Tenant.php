<?php

namespace App\Models;

use App\Enums\TenantStatus;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\BelongsToMany;
use Illuminate\Support\Carbon;
use LogicException;

/**
 * @property TenantMembership|null $pivot
 * @property TenantStatus $status
 * @property Carbon|null $provisioned_at
 */
class Tenant extends Model
{
    protected $fillable = ['subscriber_id'];

    protected function casts(): array
    {
        return [
            'status' => TenantStatus::class,
            'provisioned_at' => 'datetime',
        ];
    }

    /** @return BelongsTo<Subscriber, $this> */
    public function subscriber(): BelongsTo
    {
        return $this->belongsTo(Subscriber::class);
    }

    /** @return BelongsToMany<User, $this, TenantMembership> */
    public function users(): BelongsToMany
    {
        return $this->belongsToMany(User::class)
            ->using(TenantMembership::class)
            ->withPivot(['id', 'role', 'is_active'])
            ->withTimestamps();
    }

    public function expectedDatabaseName(): string
    {
        if (! $this->exists || (int) $this->getKey() < 1) {
            throw new LogicException('Tenant precisa estar registrado.');
        }

        return sprintf('remotesuporte_tenant_%06d', $this->getKey());
    }
}

