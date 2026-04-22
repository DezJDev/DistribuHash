import { Component, OnInit, OnDestroy, inject } from '@angular/core'
import { Subscription } from 'rxjs'
import { WebsocketService, QueueItem } from '../../services/websocket.service'

@Component({
    selector: 'app-queue',
    standalone: true,
    templateUrl: './queue.component.html',
    styleUrl: './queue.component.css',
})
export class QueueComponent implements OnInit, OnDestroy {
    private ws = inject(WebsocketService)
    items: QueueItem[] = []
    private sub = new Subscription()

    ngOnInit(): void {
        this.sub.add(
            this.ws.queueUpdate$.subscribe(msg => {
                this.items = msg.queue
            })
        )
    }

    ngOnDestroy(): void {
        this.sub.unsubscribe()
    }
}
