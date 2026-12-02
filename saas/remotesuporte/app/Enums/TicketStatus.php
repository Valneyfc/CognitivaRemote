<?php

namespace App\Enums;

enum TicketStatus: string
{
    case Open = 'open';
    case Reviewing = 'reviewing';
    case InProgress = 'in_progress';
    case WaitingCustomer = 'waiting_customer';
    case Resolved = 'resolved';
    case Closed = 'closed';
    case Cancelled = 'cancelled';

    public function canTransitionTo(self $next): bool
    {
        return in_array($next, match ($this) {
            self::Open => [self::Reviewing, self::Cancelled],
            self::Reviewing => [self::InProgress, self::WaitingCustomer, self::Cancelled],
            self::InProgress => [self::WaitingCustomer, self::Resolved, self::Cancelled],
            self::WaitingCustomer => [self::InProgress, self::Cancelled],
            self::Resolved => [self::Closed, self::InProgress],
            self::Closed,self::Cancelled => [],
        }, true);
    }
}

