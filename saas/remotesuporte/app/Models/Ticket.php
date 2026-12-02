<?php

namespace App\Models;

use App\Enums\TicketPriority;
use App\Enums\TicketStatus;
use DateTimeInterface;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Support\Carbon;

/**
 * @property Carbon|null $opened_at
 * @property Carbon|null $resolved_at
 * @property Carbon|null $closed_at
 * @property int $aggregate
 * @property int|null $resolution_minutes
 * @property TicketStatus $status
 * @property TicketPriority $priority
 */
final class Ticket extends TenantModel
{
    protected $guarded = ['*'];

    protected $appends = ['number', 'resolution_minutes', 'closure_minutes'];

    public function getNumberAttribute(): string
    {
        return 'CH-'.str_pad((string) $this->getKey(), 6, '0', STR_PAD_LEFT);
    }

    public function getResolutionMinutesAttribute(): ?int
    {
        return $this->elapsedMinutes($this->resolved_at);
    }

    public function getClosureMinutesAttribute(): ?int
    {
        return $this->elapsedMinutes($this->closed_at);
    }

    private function elapsedMinutes(?DateTimeInterface $end): ?int
    {
        if (! $end || ! $this->opened_at) {
            return null;
        }

        return max(0, intdiv($end->getTimestamp() - $this->opened_at->getTimestamp(), 60));
    }

    protected function casts(): array
    {
        return [
            'priority' => TicketPriority::class, 'status' => TicketStatus::class,
            'opened_at' => 'datetime', 'resolved_at' => 'datetime', 'closed_at' => 'datetime',
            'cancelled_at' => 'datetime', 'rating' => 'integer',
        ];
    }

    /** @return BelongsTo<Customer, $this> */
    public function customer(): BelongsTo
    {
        return $this->belongsTo(Customer::class);
    }

    /** @return BelongsTo<Branch, $this> */
    public function branch(): BelongsTo
    {
        return $this->belongsTo(Branch::class);
    }

    /** @return BelongsTo<Device, $this> */
    public function device(): BelongsTo
    {
        return $this->belongsTo(Device::class);
    }

    /** @return BelongsTo<TicketCategory, $this> */
    public function category(): BelongsTo
    {
        return $this->belongsTo(TicketCategory::class);
    }

    /** @return BelongsTo<Team, $this> */
    public function team(): BelongsTo
    {
        return $this->belongsTo(Team::class);
    }

    /** @return HasMany<TicketHistory, $this> */
    public function histories(): HasMany
    {
        return $this->hasMany(TicketHistory::class);
    }
}

