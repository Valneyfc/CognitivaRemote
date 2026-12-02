<?php

namespace App\Models;

use App\Enums\SubscriberStatus;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\Relations\HasOne;
use Illuminate\Database\Eloquent\SoftDeletes;
use Illuminate\Support\Carbon;

/**
 * @property int $total
 * @property array<string, mixed>|null $branding
 * @property SubscriberStatus $status
 * @property Carbon|null $contracted_at
 * @property Carbon|null $trial_ends_at
 * @property Carbon|null $due_at
 */
class Subscriber extends Model
{
    use SoftDeletes;

    protected $fillable = [
        'plan_id', 'legal_name', 'trade_name', 'tax_id', 'state_registration',
        'contact_name', 'email', 'phone', 'postal_code', 'street',
        'address_number', 'complement', 'district', 'city', 'state',
        'status', 'billing_cycle', 'contracted_at', 'trial_ends_at', 'due_at',
    ];

    /** @return HasMany<Subscription, $this> */
    public function subscriptions(): HasMany
    {
        return $this->hasMany(Subscription::class);
    }

    protected function casts(): array
    {
        return [
            'status' => SubscriberStatus::class,
            'contracted_at' => 'date:Y-m-d',
            'trial_ends_at' => 'date:Y-m-d',
            'due_at' => 'date:Y-m-d',
            'branding' => 'array',
        ];
    }

    /** @return HasOne<Tenant, $this> */
    public function tenant(): HasOne
    {
        return $this->hasOne(Tenant::class);
    }

    /** @return BelongsTo<Plan, $this> */
    public function plan(): BelongsTo
    {
        return $this->belongsTo(Plan::class)->withTrashed();
    }
}

