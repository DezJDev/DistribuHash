import { Component, OnInit, OnDestroy, inject } from '@angular/core'
import { Subscription } from 'rxjs'
import {
    WebsocketService,
    ResultMessage,
    NotFoundMessage,
} from '../../services/websocket.service'

interface ResultEntry {
    hash: string
    solution?: string
    cached?: boolean
    notFound?: boolean
}

@Component({
    selector: 'app-results',
    standalone: true,
    templateUrl: './results.component.html',
    styleUrl: './results.component.css',
})
export class ResultsComponent implements OnInit, OnDestroy {
    private ws = inject(WebsocketService)
    entries: ResultEntry[] = []
    private sub = new Subscription()

    ngOnInit(): void {
        this.sub.add(
            this.ws.result$.subscribe((msg: ResultMessage) => {
                this.entries.unshift({
                    hash: msg.hash,
                    solution: msg.solution,
                    cached: msg.cached,
                })
            })
        )
        this.sub.add(
            this.ws.notFound$.subscribe((msg: NotFoundMessage) => {
                this.entries.unshift({
                    hash: msg.hash,
                    notFound: true,
                })
            })
        )
    }

    ngOnDestroy(): void {
        this.sub.unsubscribe()
    }
}
