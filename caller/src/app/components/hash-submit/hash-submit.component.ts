import { Component, inject } from '@angular/core'
import { FormsModule } from '@angular/forms'
import { WebsocketService } from '../../services/websocket.service'
import { Md5 } from 'ts-md5'

@Component({
    selector: 'app-hash-submit',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './hash-submit.component.html',
    styleUrl: './hash-submit.component.css',
})
export class HashSubmitComponent {
    private ws = inject(WebsocketService)
    passwordInput = ''

    isValid(): boolean {
        return /^[a-zA-Z0-9]{4}$/.test(this.passwordInput)
    }

    submit(): void {
        if (this.isValid()) {
            const md5Hash = Md5.hashStr(this.passwordInput)
            this.ws.crack(md5Hash)
            this.passwordInput = ''
        }
    }
}
