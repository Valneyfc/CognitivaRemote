<?php

namespace App\Models;

use App\Enums\BillingCycle;
use App\Enums\SubscriptionStatus;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Support\Carbon;

/**
 * @property SubscriptionStatus $status
 * @property BillingCycle $billing_cycle
 * @property string $contracted_price
 * @property Carbon $starts_at
 * @property Carbon|null $trial_ends_at
 * @property Carbon|null $next_due_at
 */
class Subscription extends Model
{
    protected $guarded = ['*'];

    protected function casts(): array
    {
        return [
            'billing_cycle' => BillingCycle::class,
            'status' => SubscriptionStatus::class,
            'contracted_price' => 'decimal:2',
            'starts_at' => 'date:Y-m-d',
            'trial_ends_at' => 'date:Y-m-d',
            'next_due_at' => 'date:Y-m-d',
            'cancelled_at' => 'datetime',
        ];
    }

    /** @return BelongsTo<Subscriber, $this> */
    public function subscriber(): BelongsTo
    {
        return $this->belongsTo(Subscriber::class)->withTrashed();
    }

    /** @return BelongsTo<Plan, $this> */
    public function plan(): BelongsTo
    {
        return $this->belongsTo(Plan::class)->withTrashed();
    }

    /** @return HasMany<Invoice, $this> */
    public function invoices(): HasMany
    {
        return $this->hasMany(Invoice::class);
    }
}

